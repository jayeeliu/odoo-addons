from odoo import models, fields, api


class ProductMatchingWizard(models.TransientModel):
    _name = 'product.matching.wizard'
    _description = 'Smart Product Matching Wizard'

    sale_order_id = fields.Many2one('sale.order', string='Sale Order')

    def action_match(self):
        # Implementation placeholder
        return {'type': 'ir.actions.act_window_close'}
