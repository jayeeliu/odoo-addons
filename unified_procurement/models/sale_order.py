from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    po_ids = fields.One2many(
        'purchase.order', 'sale_source_id', string='Linked Purchase Orders')

    procurement_state = fields.Selection([
        ('draft', 'Draft'),
        ('matching', 'Matching Products'),
        ('to_split', 'Ready to Purchase'),
        ('purchasing', 'Purchasing'),
        ('partial', 'Partially Purchased'),
        ('done', 'Purchased'),
    ], string='Procurement Status', default='draft', tracking=True)

    def action_smart_matching(self):
        """Launch wizard to match products"""
        self.ensure_one()
        return {
            'name': 'Smart Product Matching',
            'type': 'ir.actions.act_window',
            'res_model': 'product.matching.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id}
        }

    def action_generate_pos(self):
        """Launch wizard to split POs"""
        self.ensure_one()
        return {
            'name': 'Generate Purchase Orders',
            'type': 'ir.actions.act_window',
            'res_model': 'generate.po.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id}
        }


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    original_description = fields.Char(string='Original Description from Customer')
    original_specs = fields.Char(string='Original Specs')
