# Copyright 2016 Eficent Business and IT Consulting Services S.L.
# Copyright 2016 Serpent Consulting Services Pvt. Ltd.
# Copyright 2017 LasLabs Inc.
# Copyright 2021 Tecnativa - Jairo Llopis
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo.orm import domains
from odoo.orm.utils import SQL_OPERATORS
from odoo.tools import SQL

_logger = logging.getLogger(__name__)


def post_load():
    """Patch domain operators to enable the fuzzy search operator."""
    # Odoo 19: Register the "%" (fuzzy/similarity) operator
    # CONDITION_OPERATORS is a modifiable set in odoo.orm.domains
    domains.CONDITION_OPERATORS.add("%")

    # Add the SQL operator mapping for the % operator
    # This tells Odoo how to convert the % operator to SQL
    SQL_OPERATORS["%"] = SQL(" %% ")


def post_init_hook(env):
    """Set the PostgreSQL similarity threshold after module installation."""
    # Get the configured similarity threshold from system parameters
    threshold = env["ir.config_parameter"].sudo().get_param(
        "base_search_fuzzy.similarity_threshold", default="0.15"
    )
    try:
        threshold = float(threshold)
        if threshold < 0 or threshold > 1:
            threshold = 0.15
    except (ValueError, TypeError):
        threshold = 0.15

    # Set the PostgreSQL similarity threshold for the current session
    # Note: This only affects the current database session
    # For persistent configuration, it needs to be set in postgresql.conf
    # or via ALTER SYSTEM SET pg_trgm.similarity_threshold
    try:
        env.cr.execute(
            "SET pg_trgm.similarity_threshold = %s", (threshold,)
        )
        _logger.info(
            "PostgreSQL trigram similarity threshold set to %s", threshold
        )
    except Exception as e:
        _logger.warning(
            "Could not set pg_trgm.similarity_threshold: %s. "
            "Make sure the pg_trgm extension is installed.",
            e,
        )
