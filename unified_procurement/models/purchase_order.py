from odoo import models, fields, api


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    sale_source_id = fields.Many2one(
        'sale.order', string='Source Sale Order', readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        # TODO: Add logic to update SO status
        return orders

    def write(self, vals):
        res = super().write(vals)
        # TODO: Add logic to sync changes to SO
        return res
