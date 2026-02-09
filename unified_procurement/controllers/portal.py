from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal


class CustomerPortalInherit(CustomerPortal):

    @http.route(['/my/requirements/new'], type='http', auth="user", website=True)
    def portal_new_requirement(self, **kwargs):
        return request.render("unified_procurement.portal_create_requirement", {})
