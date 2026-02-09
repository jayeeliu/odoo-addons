{
    'name': 'Unified Procurement Platform',
    'version': '19.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Unified platform for customer procurement and supplier management',
    'description': """
    Unified Procurement Platform
    ============================
    Key features:
    - Customer requirement import via Portal
    - Smart product matching
    - Automatic PO splitting based on suppliers
    - Bidirectional synchronization between SO and PO
    """,
    'author': 'Antigravity',
    'depends': ['sale_management', 'purchase', 'website_sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/sale_order_views.xml',
        'views/purchase_order_views.xml',
        'views/wizard_views.xml',
    ],
    'application': True,
    'license': 'LGPL-3',
}
