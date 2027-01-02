{
    'name': 'PashuMitra Inventory, Pharmacy & Finance',
    'version': '20.0.1.0.0',
    'category': 'Services/Veterinary',
    'summary': 'Pharmacy inventory, batch/expiry tracking, low-stock alerts, GST invoicing, payments, wellness packages, portal, and OWL 3 dashboard',
    'description': """
PashuMitra — Inventory, Pharmacy & Finance Module (Member 4)
============================================================
Extends standard Odoo Inventory (stock, stock.lot, product.template) and
Accounting (account.move, account.tax, account.payment) with veterinary
pharmacy metadata, batch/expiry alerts, low-stock thresholds, differentiated
GST taxes (vet healthcare vs pharmacy vs grooming/boarding), wellness plans
with atomic usage counters, customer portal sections, and an OWL 3 dashboard.
    """,
    'author': 'PashuMitra Team (Member 4)',
    'license': 'LGPL-3',
    'depends': [
        'pashumitra_core',
        'stock',
        'account',
    ],
    'data': [
        'security/pashumitra_finance_security.xml',
        'data/ir_sequence_data.xml',
        'data/finance_data.xml',
        'data/ir_cron_data.xml',
        'views/product_views.xml',
        'views/stock_lot_views.xml',
        'views/account_move_views.xml',
        'views/wellness_views.xml',
        'views/pet_partner_inherit_views.xml',
        'views/finance_dashboard_views.xml',
        'views/portal_templates.xml',
        'views/finance_menus.xml',
        'security/ir.access.csv',
    ],
    'assets': {
        'web.assets_backend': [
            'pashumitra_finance/static/src/dashboard/dashboard.js',
            'pashumitra_finance/static/src/dashboard/dashboard.xml',
            'pashumitra_finance/static/src/dashboard/dashboard.scss',
        ],
    },
    'installable': True,
    'application': False,
    'sequence': 40,
}
