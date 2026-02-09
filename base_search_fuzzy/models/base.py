# Copyright 2016 ForgeFlow S.L.
# Copyright 2016 Serpent Consulting Services Pvt. Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


class BaseModelExtend(models.AbstractModel):
    """Extend base model to enable fuzzy-like search when trigram indexes exist."""

    _inherit = "base"

    @api.model
    def _enhance_search_name(self, name):
        """
        Enhance the search pattern for fuzzy-like matching.
        
        Instead of using the % operator (which has compatibility issues with
        Odoo 19's domain optimizer), we use enhanced ilike patterns that:
        1. Split search terms by space
        2. Match each term individually with wildcards
        
        For example, "annwa toilet" becomes matching against each word separately.
        """
        if not name or not name.strip():
            return name, "ilike"
        
        # Return the name as-is, let the search handle each word
        return name, "ilike"

    @api.model
    def _build_fuzzy_domain(self, name, base_domain=None):
        """Build a domain that matches records containing all search terms."""
        if base_domain is None:
            base_domain = []
        
        if not name or not name.strip():
            return base_domain
        
        # Split search terms
        terms = name.strip().split()
        if len(terms) <= 1:
            # Single term, use normal ilike
            return base_domain
        
        # For multiple terms, search for records containing all terms
        # e.g., "annwa toilet" -> name ilike '%annwa%' AND name ilike '%toilet%'
        fuzzy_domain = []
        for term in terms:
            if term:
                fuzzy_domain.append(("name", "ilike", term))
        
        if len(fuzzy_domain) > 1:
            # Combine with AND
            fuzzy_domain = ["&"] * (len(fuzzy_domain) - 1) + fuzzy_domain
        
        if base_domain:
            return ["&"] + fuzzy_domain + base_domain
        return fuzzy_domain

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        """Override to use fuzzy-like search when trigram index exists."""
        if name and operator in ("ilike", "like"):
            try:
                # Check if a trigram index exists for the 'name' field
                if self.env["trgm.index"].index_exists(self._name, "name"):
                    # Split search terms and search for each
                    terms = name.strip().split()
                    if len(terms) > 1:
                        _logger.info(
                            "Using multi-term search for %s: terms=%s",
                            self._name, terms
                        )
                        # Build domain for all terms
                        fuzzy_domain = []
                        for term in terms:
                            if term:
                                fuzzy_domain.append(("name", operator, term))
                        
                        if len(fuzzy_domain) > 1:
                            # Combine with AND - all terms must match
                            combined = ["&"] * (len(fuzzy_domain) - 1) + fuzzy_domain
                            # Merge with existing domain
                            if domain:
                                combined = ["&"] + combined + list(domain)
                            
                            # Call search directly with our custom domain
                            records = self.search(combined, limit=limit)
                            return [(rec.id, rec.display_name) for rec in records]
            except Exception as e:
                _logger.debug("Error in fuzzy name_search: %s", e)
        
        return super().name_search(name, domain, operator, limit)

    @api.model
    def web_name_search(self, name, specification, domain=None, operator="ilike", limit=100):
        """Override web_name_search to use fuzzy-like search."""
        if name and operator in ("ilike", "like"):
            try:
                # Check if a trigram index exists
                if self.env["trgm.index"].index_exists(self._name, "name"):
                    terms = name.strip().split()
                    if len(terms) > 1:
                        _logger.info(
                            "web_name_search: multi-term search for %s: '%s'",
                            self._name, name
                        )
                        # Build domain for all terms
                        fuzzy_domain = []
                        for term in terms:
                            if term:
                                fuzzy_domain.append(("name", operator, term))
                        
                        if len(fuzzy_domain) > 1:
                            # Combine with AND
                            combined = ["&"] * (len(fuzzy_domain) - 1) + fuzzy_domain
                            if domain:
                                combined = ["&"] + combined + list(domain)
                            
                            # Get records matching our domain
                            records = self.search(combined, limit=limit)
                            
                            # Return in the expected format
                            if len(specification) == 1 and 'display_name' in specification:
                                return [
                                    {
                                        'id': rec.id,
                                        'display_name': rec.display_name,
                                        '__formatted_display_name': rec.with_context(
                                            formatted_display_name=True
                                        ).display_name
                                    }
                                    for rec in records
                                ]
                            return records.web_read(specification)
            except Exception as e:
                _logger.debug("Error in fuzzy web_name_search: %s", e)
        
        return super().web_name_search(name, specification, domain, operator, limit)
