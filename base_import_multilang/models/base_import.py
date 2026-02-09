# Copyright 2024 Custom
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

import logging
import re

from odoo import api, models

_logger = logging.getLogger(__name__)

# Pattern to match language suffix in column names:
# - "Name (zh_CN)" -> ("Name", "zh_CN")
# - "Name (ZH)" -> ("Name", "ZH")
# - "name (zh_cn)" -> ("name", "zh_cn") - case insensitive!
# - "Description (EN)" -> ("Description", "EN")
LANG_COLUMN_PATTERN = re.compile(r'^(.+?)\s*\(([a-zA-Z]{2}(?:[_-][a-zA-Z]{2})?)\)$', re.IGNORECASE)

# Mapping short language codes to full locale codes
# Includes both uppercase and lowercase variants
LANG_CODE_MAPPING = {
    # Uppercase short codes
    'ZH': 'zh_CN',
    'CN': 'zh_CN',
    'EN': 'en_US',
    'US': 'en_US',
    'ID': 'id_ID',
    'JA': 'ja_JP',
    'JP': 'ja_JP',
    'DE': 'de_DE',
    'FR': 'fr_FR',
    'ES': 'es_ES',
    # Full codes (both cases)
    'zh_CN': 'zh_CN',
    'zh_cn': 'zh_CN',
    'ZH_CN': 'zh_CN',
    'en_US': 'en_US',
    'en_us': 'en_US',
    'EN_US': 'en_US',
    'id_ID': 'id_ID',
    'id_id': 'id_ID',
    'ID_ID': 'id_ID',
    'ja_JP': 'ja_JP',
    'ja_jp': 'ja_JP',
}

# Field name mappings for common labels
# Maps column base names to Odoo field names
FIELD_NAME_MAPPINGS = {
    # Name fields
    'name': 'name',
    'product name': 'name',
    '名称': 'name',
    '产品名称': 'name',
    
    # Description fields - both internal and sales descriptions
    'description': 'description',  # Internal description
    'internal description': 'description',
    'sales description': 'description_sale',
    'sale description': 'description_sale',
    'purchase description': 'description_purchase',
    'description_sale': 'description_sale',
    'description_purchase': 'description_purchase',
    '描述': 'description',
    '产品描述': 'description',
    '产品说明': 'description',
    '销售描述': 'description_sale',
}


class BaseImportMultilang(models.TransientModel):
    """Extend base_import.import to support multi-language columns."""

    _inherit = 'base_import.import'

    def _extract_translation_columns(self, columns, fields):
        """
        Extract translation columns from the import columns.
        
        Args:
            columns: List of column header names
            fields: List of field names that columns are mapped to (False if not mapped)
        
        Returns:
            dict: {column_index: {'field': field_name, 'lang': lang_code, 'full_lang': full_locale}}
        """
        translation_columns = {}
        
        # First, build a map of base column names to their mapped field
        # e.g., "Name" from "Name (en_US)" -> "name" field
        base_name_to_field = {}
        for idx, column in enumerate(columns):
            if not column:
                continue
            column_str = str(column).strip()
            match = LANG_COLUMN_PATTERN.match(column_str)
            if match:
                base_name = match.group(1).strip().lower()
                # Check if this column is mapped to a field
                if idx < len(fields) and fields[idx]:
                    mapped_field = fields[idx]
                    # Store this as the field for this base name
                    if base_name not in base_name_to_field:
                        base_name_to_field[base_name] = mapped_field
                        _logger.info("Multilang: Base '%s' is mapped to field '%s'", base_name, mapped_field)
        
        # Now extract translation columns (only for UNMAPPED columns)
        for idx, column in enumerate(columns):
            if not column:
                continue
            
            # Skip columns that are already mapped to a field
            # Those are handled by the main import process
            if idx < len(fields) and fields[idx]:
                _logger.debug("Multilang: Skipping column [%d] '%s' - already mapped to field '%s'", 
                             idx, column, fields[idx])
                continue
            
            column_str = str(column).strip()
            match = LANG_COLUMN_PATTERN.match(column_str)
            if match:
                base_name, lang_code = match.groups()
                base_name_lower = base_name.strip().lower()
                
                # Convert short lang code to full locale
                full_lang = LANG_CODE_MAPPING.get(lang_code.upper(), lang_code)
                
                # First, try to use the field that the base column is mapped to
                # e.g., if "Name (en_US)" is mapped to "name", use "name" for "Name (zh_CN)" too
                field_name = base_name_to_field.get(base_name_lower)
                
                # If not found in mapping, fall back to FIELD_NAME_MAPPINGS
                if not field_name:
                    field_name = self._resolve_field_name(base_name.strip())
                
                if field_name:
                    translation_columns[idx] = {
                        'field': field_name,
                        'lang': lang_code,
                        'full_lang': full_lang,
                        'column_name': column_str,
                        'base_name': base_name.strip(),
                    }
                    _logger.info(
                        "Multilang: Detected translation column [%d]: '%s' -> field='%s', lang='%s' (full: %s)",
                        idx, column_str, field_name, lang_code, full_lang
                    )
                else:
                    _logger.warning(
                        "Multilang: Column '%s' has language suffix but field '%s' not recognized",
                        column_str, base_name
                    )
        
        _logger.info("Multilang: Found %d translation columns", len(translation_columns))
        return translation_columns

    def _resolve_field_name(self, base_name):
        """
        Resolve the column base name to an Odoo field name.
        """
        normalized = base_name.lower().strip()
        return FIELD_NAME_MAPPINGS.get(normalized)

    def _apply_translations_sql(self, record, field_name, translations):
        """
        Apply translations using direct SQL to properly merge with existing translations.
        
        For fields with translate=True, Odoo stores translations as JSONB:
        {"en_US": "English", "zh_CN": "中文", "id_ID": "Indonesian"}
        
        This method merges new translations without overwriting existing ones.
        
        Args:
            record: The record to update
            field_name: Name of the field to update
            translations: Dict of {lang_code: translated_value}
        """
        from odoo.tools.sql import SQL
        from psycopg2.extras import Json
        
        # Get a fallback value for en_US if not present
        fallback_value = (
            translations.get('en_US') or 
            translations.get(self.env.lang) or
            next((v for v in translations.values() if v), None)
        )
        
        # Prepare translations dict with None for empty strings
        clean_translations = {
            lang: (value if value else None)
            for lang, value in translations.items()
        }
        
        # Use SQL to merge translations into the JSONB field
        # This is the same approach as update_field_translations() internally
        self.env.cr.execute(SQL(
            """ UPDATE %(table)s
                SET %(field)s = NULLIF(
                    jsonb_strip_nulls(%(fallback)s || COALESCE(%(field)s, '{}'::jsonb) || %(value)s),
                    '{}'::jsonb)
                WHERE id = %(id)s
            """,
            table=SQL.identifier(record._table),
            field=SQL.identifier(field_name),
            fallback=Json({'en_US': fallback_value}),
            value=Json(clean_translations),
            id=record.id,
        ))
        
        # Invalidate the cache for this field
        record.invalidate_recordset([field_name])
        record.modified([field_name])

    def _apply_translations(self, model_name, imported_ids, columns, data_rows, translation_columns):
        """
        Apply translations to imported records.
        
        Args:
            model_name: The model being imported (e.g., 'product.template')
            imported_ids: List of record IDs from import result
            columns: Original column headers
            data_rows: All data rows (excluding header)
            translation_columns: Dict from _extract_translation_columns
        """
        if not imported_ids or not translation_columns or not data_rows:
            _logger.info("Multilang: No translations to apply (ids=%s, trans_cols=%s, rows=%s)",
                        len(imported_ids) if imported_ids else 0,
                        len(translation_columns),
                        len(data_rows) if data_rows else 0)
            return
        
        Model = self.env[model_name]
        applied_count = 0
        
        _logger.info(
            "Multilang: Applying translations for model=%s, %d records, %d translation columns, %d data rows",
            model_name, len(imported_ids), len(translation_columns), len(data_rows)
        )
        
        # Process each imported record
        for row_idx, record_id in enumerate(imported_ids):
            if not record_id:
                continue
            
            if row_idx >= len(data_rows):
                _logger.warning("Multilang: Row index %d exceeds data rows count %d", row_idx, len(data_rows))
                break
            
            row = data_rows[row_idx]
            record = Model.browse(record_id)
            if not record.exists():
                continue
            
            # Debug: log the row data
            _logger.info("Multilang: Processing row %d for record %s, row has %d columns", 
                        row_idx, record_id, len(row) if row else 0)
            _logger.debug("Multilang: Row data: %s", row[:20] if len(row) > 20 else row)
            
            # Group translations by field -> {lang: value}
            field_translations = {}
            for col_idx, col_info in translation_columns.items():
                _logger.debug("Multilang: Checking col_idx=%d, col_info=%s", col_idx, col_info)
                if col_idx < len(row):
                    value = row[col_idx]
                    _logger.info("Multilang: Column %d (%s): value=%r", 
                                col_idx, col_info.get('column_name', '?'), value)
                    if value and str(value).strip():
                        full_lang = col_info['full_lang']
                        field = col_info['field']
                        
                        if field not in field_translations:
                            field_translations[field] = {}
                        field_translations[field][full_lang] = str(value).strip()
                else:
                    _logger.warning("Multilang: Column %d exceeds row length %d", col_idx, len(row))
            
            # Apply translations for each field
            for field_name, lang_values in field_translations.items():
                try:
                    field_obj = Model._fields.get(field_name)
                    if not field_obj:
                        _logger.warning("Multilang: Field '%s' not found in model %s", field_name, model_name)
                        continue
                    
                    # Check if field is translatable
                    if not field_obj.translate:
                        _logger.warning("Multilang: Field '%s' is not translatable", field_name)
                        continue
                    
                    # For fields with translate=True (Char, Text without html_translate), 
                    # we need to update the JSONB column directly to merge translations
                    # without overwriting existing ones
                    if field_obj.translate is True:
                        # Use direct SQL to merge translations into the JSONB field
                        # This is similar to what update_field_translations does internally
                        self._apply_translations_sql(record, field_name, lang_values)
                        applied_count += 1
                        _logger.info(
                            "Multilang: Applied translations (translate=True) for record %s, field=%s, langs=%s",
                            record_id, field_name, list(lang_values.keys())
                        )
                    elif callable(field_obj.translate):
                        # For fields with callable translate (like html_translate for Html fields),
                        # use the same SQL approach as translate=True.
                        # In import scenarios, we're replacing the entire content, not doing
                        # term-by-term translation, so JSONB direct write is appropriate.
                        # The update_field_translations method requires term mapping format
                        # {lang: {old_term: new_term}} which doesn't work for full replacement.
                        self._apply_translations_sql(record, field_name, lang_values)
                        applied_count += 1
                        _logger.info(
                            "Multilang: Applied translations (callable/html) for record %s, field=%s, langs=%s",
                            record_id, field_name, list(lang_values.keys())
                        )
                except Exception as e:
                    _logger.error(
                        "Multilang: Failed to apply translation for record %s, field=%s: %s",
                        record_id, field_name, e, exc_info=True
                    )
        
        _logger.info("Multilang: Applied %d translation updates for %d records", applied_count, len(imported_ids))

    def execute_import(self, fields, columns, options, dryrun=False):
        """
        Override execute_import to handle multi-language columns.
        
        After the main import completes, applies translations for any
        language-suffixed columns.
        """
        _logger.info("Multilang: execute_import called with %d fields, %d columns, dryrun=%s",
                    len(fields), len(columns), dryrun)
        _logger.debug("Multilang: Columns = %s", columns)
        
        # Detect translation columns before processing
        translation_columns = self._extract_translation_columns(columns, fields)
        
        # Read file data for translation extraction (before main import)
        data_rows = []
        if translation_columns and not dryrun:
            try:
                file_result = self._read_file(options)
                # _read_file returns (length, rows) tuple for CSV/Excel
                if isinstance(file_result, tuple):
                    _file_length, rows = file_result
                else:
                    rows = file_result
                    
                if rows:
                    # Skip header if has_headers is True
                    skip = 1 if options.get('has_headers') else 0
                    data_rows = rows[skip:]
                    _logger.info("Multilang: Read %d data rows (skipped %d header rows), first row has %d columns", 
                                len(data_rows), skip, len(data_rows[0]) if data_rows else 0)
            except Exception as e:
                _logger.error("Multilang: Failed to read file for translation extraction: %s", e)
        
        # Call parent implementation for the main import
        result = super().execute_import(fields, columns, options, dryrun)
        
        # Handle case where ids might be False instead of a list
        imported_ids = result.get('ids') or []
        messages = result.get('messages') or []
        
        _logger.info("Multilang: Parent import returned %d ids, %d messages",
                    len(imported_ids) if isinstance(imported_ids, list) else 0,
                    len(messages) if isinstance(messages, list) else 0)
        
        # Apply translations if import was successful and not a dry run
        if not dryrun and imported_ids and translation_columns and data_rows:
            try:
                self._apply_translations(
                    self.res_model,
                    imported_ids,
                    columns,
                    data_rows,
                    translation_columns
                )
            except Exception as e:
                _logger.error("Multilang: Failed to apply translations: %s", e, exc_info=True)
                # Don't fail the entire import, just log the error
        
        return result

