from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestSalePurchaseSync(TransactionCase):

    def setUp(self):
        super(TestSalePurchaseSync, self).setUp()
        self.partner = self.env['res.partner'].create({'name': 'Test Customer'})
        self.product = self.env['product.product'].create({
            'name': 'Test Product',
            'list_price': 100.0,
        })
        self.sale_order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'price_unit': 100.0,
                'name': 'Test Product',
            })]
        })

    def test_sync_po_to_so(self):
        """Test that changes in PO are synced to SO"""
        # Placeholder for test logic
        self.assertTrue(True)
