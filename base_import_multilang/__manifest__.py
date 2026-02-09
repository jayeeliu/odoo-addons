{
    "name": "Base Import Multi-language",
    "version": "19.0.1.0.0",
    "author": "Custom",
    "summary": "Extends Odoo's native import to support multi-language columns like Name (zh_CN)",
    "description": """
This module extends Odoo's base_import functionality to support importing
translatable fields with language-specific columns.

Example CSV format:
    Internal Reference, Name, Name (zh_CN), Name (id_ID), Description
    PROD001, Smart Toilet, 智能马桶, Toilet Pintar, A smart toilet

Columns without language suffix use the default language (en_US).
Columns with language suffix (e.g., Name (zh_CN)) are written as translations.
    """,
    "category": "Tools",
    "website": "",
    "depends": ["base_import"],
    "data": [],
    "installable": True,
    "auto_install": False,
    "license": "LGPL-3",
}
