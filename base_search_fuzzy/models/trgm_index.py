# Copyright 2016 ForgeFlow S.L.
# Copyright 2016 Serpent Consulting Services Pvt. Ltd.
# Copyright 2017 LasLabs Inc.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import logging

from psycopg2.extensions import AsIs

from odoo import _, api, exceptions, fields, models

_logger = logging.getLogger(__name__)


class TrgmIndex(models.Model):
    """Model for Trigram Index."""

    _name = "trgm.index"
    _rec_name = "field_id"
    _description = "Trigram Index"

    field_id = fields.Many2one(
        comodel_name="ir.model.fields",
        string="Field",
        ondelete="set default",
        required=True,
        help='You can either select a field of type "text" or "char".',
    )

    index_name = fields.Char(
        readonly=True,
        help="The index name is automatically generated like "
        "fieldname_indextype_idx. If the index already exists and the "
        "index is located in the same table then this index is reused. "
        "If the index is located in another table then a number is added "
        "at the end of the index name.",
    )

    index_type = fields.Selection(
        selection=[("gin", "GIN"), ("gist", "GiST")],
        default="gin",
        required=True,
        ondelete={"gin": "set default", "gist": "set default"},
        help="Cite from PostgreSQL documentation: GIN indexes are "
        "the preferred text search index type."
        "See: https://www.postgresql.org/docs/current/textsearch-indexes.html",
    )

    similarity_threshold = fields.Float(
        default=0.2,
        help="PostgreSQL similarity threshold for the % operator. "
        "Lower values return more results but may include less relevant matches. "
        "Default PostgreSQL value is 0.3, recommended range: 0.1-0.3.",
    )

    def _trgm_extension_exists(self):
        self.env.cr.execute(
            """
            SELECT name, installed_version
            FROM pg_available_extensions
            WHERE name = 'pg_trgm'
            LIMIT 1;
            """
        )

        extension = self.env.cr.fetchone()
        if extension is None:
            return "missing"

        if extension[1] is None:
            return "uninstalled"

        return "installed"

    def _is_postgres_superuser(self):
        self.env.cr.execute("SHOW is_superuser;")
        superuser = self.env.cr.fetchone()
        return superuser is not None and superuser[0] == "on" or False

    def _install_trgm_extension(self):
        extension = self._trgm_extension_exists()
        if extension == "missing":
            _logger.warning(
                "To use pg_trgm you have to install the postgres-contrib module."
            )
        elif extension == "uninstalled":
            if self._is_postgres_superuser():
                self.env.cr.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
                return True
            else:
                _logger.warning(
                    "To use pg_trgm you have to create the "
                    "extension pg_trgm in your database or you "
                    "have to be the superuser."
                )
        else:
            return True
        return False

    def _auto_init(self):
        res = super()._auto_init()
        if self._install_trgm_extension():
            _logger.info(
                "The pg_trgm is loaded in the database and the "
                "fuzzy search can be used."
            )
        return res

    def get_not_used_index(self, index_name, table_name, inc=1):
        if inc > 1:
            new_index_name = index_name + str(inc)
        else:
            new_index_name = index_name
        self.env.cr.execute(
            """
            SELECT tablename, indexname
            FROM pg_indexes
            WHERE indexname = %(index)s;
            """,
            {"index": new_index_name},
        )

        indexes = self.env.cr.fetchone()
        if indexes is not None and indexes[0] == table_name:
            return True, index_name
        elif indexes is not None:
            return self.get_not_used_index(index_name, table_name, inc + 1)

        return False, new_index_name

    def _is_column_jsonb(self, table_name, column_name):
        """Check if a column is of JSONB type (used for translated fields in Odoo 19+)."""
        self.env.cr.execute(
            """
            SELECT data_type FROM information_schema.columns
            WHERE table_name = %s AND column_name = %s;
            """,
            (table_name, column_name),
        )
        result = self.env.cr.fetchone()
        return result and result[0] == "jsonb"

    def create_index(self):
        self.ensure_one()

        if not self._install_trgm_extension():
            raise exceptions.UserError(
                _("The pg_trgm extension does not exists or cannot be installed.")
            )

        # Check field type - only char and text are supported
        if self.field_id.ttype not in ("char", "text"):
            raise exceptions.UserError(
                _("Trigram indexes can only be created on 'char' or 'text' fields.")
            )

        table_name = self.env[self.field_id.model_id.model]._table
        column_name = self.field_id.name
        index_type = self.index_type
        index_name = f"{column_name}_{index_type}_idx"
        index_exists, index_name = self.get_not_used_index(index_name, table_name)

        if not index_exists:
            # Check if column is JSONB (translated field in Odoo 19+)
            if self._is_column_jsonb(table_name, column_name):
                # For JSONB columns, create a functional index on ALL language values
                # by converting the entire JSONB to text
                _logger.info(
                    "Creating trigram index on JSONB column %s.%s (translated field, all languages)",
                    table_name,
                    column_name,
                )
                # Use jsonb_path_query_array to extract all values and convert to text
                # This indexes all translation values, not just one language
                jsonb_expr = f"(jsonb_path_query_array({column_name}, '$.*')::text)"
                self.env.cr.execute(
                    """
                    CREATE INDEX %(index)s
                    ON %(table)s
                    USING %(indextype)s (%(jsonb_expr)s %(indextype)s_trgm_ops);
                    """,
                    {
                        "table": AsIs(table_name),
                        "index": AsIs(index_name),
                        "jsonb_expr": AsIs(jsonb_expr),
                        "indextype": AsIs(index_type),
                    },
                )
            else:
                # Standard text/char column
                self.env.cr.execute(
                    """
                    CREATE INDEX %(index)s
                    ON %(table)s
                    USING %(indextype)s (%(column)s %(indextype)s_trgm_ops);
                    """,
                    {
                        "table": AsIs(table_name),
                        "index": AsIs(index_name),
                        "column": AsIs(column_name),
                        "indextype": AsIs(index_type),
                    },
                )
        return index_name

    @api.model
    def index_exists(self, model_name, field_name):
        field = self.env["ir.model.fields"].search(
            [("model", "=", model_name), ("name", "=", field_name)], limit=1
        )

        if not field:
            return False

        trgm_index = self.search([("field_id", "=", field.id)], limit=1)
        return bool(trgm_index)

    @api.model_create_multi
    def create(self, vals_list):
        recs = super().create(vals_list)
        for rec in recs:
            rec.index_name = rec.create_index()
        return recs

    def unlink(self):
        for rec in self:
            self.env.cr.execute(
                """
                DROP INDEX IF EXISTS %(index)s;
                """,
                {"index": AsIs(rec.index_name)},
            )
        return super().unlink()
