{
    "name" : "Product Image Import From URL",
    "version":"19.0.1.0.0",
    "author" : "Zehntech Technologies Inc.",
    'summary': "Import product images via URLs or local files (Excel/CSV) with Odoo's app. Supports bulk/individual imports, matching by ID/Internal Reference. Automates image updates and creation, integrating with Sales. Includes validation, error handling, and secure transmission.",
    "desription" : """This module allows users to import product images from URLs or local files. Supports bulk import via CSV/Excel.""",
    "category" : "Sales" ,
    "company": "Zehntech Technologies Inc.",
    "maintainer": "Zehntech Technologies Inc.",
    "contributor": "Zehntech Technologies Inc.",
    "website": "https://www.zehntech.com/",
    "support": "odoo-support@zehntech.com",
    "depends" : ["base", "web", "sale_management"],
   
    "data" : [  
         'views/product_import.xml',
         'views/product_template_form_view.xml',
         'security/ir.model.access.csv',
    ], 
    'i18n': [
            'i18n/es.po',
            'i18n/fr.po',
            'i18n/de.po',
            'i18n/ja_JP.po',
    ],
    "images": [
            "static/description/banner.gif",
    ],
    'license': 'OPL-1',
    "installable" : True,
    "application" : True,
    'price': 00.00,
    'currency': 'USD'
}