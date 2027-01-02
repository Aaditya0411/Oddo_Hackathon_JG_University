{
    "name": "PashuMitra Pharmacy",
    "summary": "Veterinary pharmacy inventory, batch expiry tracking, low-stock alerts, and quick purchase reordering",
    "version": "18.0.1.0.0",
    "category": "Pet Care Management",
    "author": "PashuMitra Team (JG University Hackathon)",
    "license": "AGPL-3",
    "depends": [
        "pashumitra_core",
        "stock",
        "product_expiry",
        "purchase",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_cron_data.xml",
        "data/pharmacy_data.xml",
        "wizard/pharmacy_reorder_wizard_views.xml",
        "views/product_views.xml",
        "views/stock_lot_views.xml",
        "views/pharmacy_menus.xml",
    ],
    "demo": [
        "demo/pharmacy_demo.xml",
    ],
    "installable": True,
    "application": False,
}
