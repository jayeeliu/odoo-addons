# Copyright 2026 ForgeFlow
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class ProductCategory(models.Model):
    _inherit = "product.category"

    name = fields.Char(translate=True)
    # Note: complete_name is kept as stored (default from base module) for SQL ordering
    # Only display_name is overridden for dynamic translation

    display_name = fields.Char(
        compute="_compute_display_name", recursive=True, store=False
    )

    def _get_translated_complete_name(self):
        """Build hierarchical name using translated names."""
        self.ensure_one()
        names = []
        current = self
        while current:
            names.append(current.name or "")
            current = current.parent_id
        return " / ".join(reversed(names))

    @api.depends_context("lang")
    def _compute_display_name(self):
        for category in self:
            category.display_name = category._get_translated_complete_name()
