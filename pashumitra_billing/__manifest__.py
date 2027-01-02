{
    "name": "PashuMitra Billing & Analytics Dashboard",
    "summary": "Indian GST invoicing (l10n_in), Cash/Card/UPI payments with UTR tracking, revenue analytics, and live OWL clinic dashboard",
    "version": "18.0.1.0.0",
    "category": "Pet Care Management",
    "author": "PashuMitra Team (JG University Hackathon)",
    "license": "AGPL-3",
    "depends": [
        "pashumitra_core",
        "pashumitra_pharmacy",
        "pashumitra_boarding",
        "pashumitra_clinical",
        "l10n_in",
        "account",
        "sale_management",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/account_payment_views.xml",
        "views/account_move_views.xml",
        "views/dashboard_views.xml",
        "report/gst_invoice_report.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pashumitra_billing/static/src/dashboard/dashboard.scss",
            "pashumitra_billing/static/src/dashboard/dashboard.xml",
            "pashumitra_billing/static/src/dashboard/dashboard.js",
        ],
    },
    "installable": True,
    "application": False,
}
