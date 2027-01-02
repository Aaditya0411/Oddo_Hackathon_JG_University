{
    "name": "PashuMitra Core",
    "summary": "Core branding, warm clinic theme, pet families, clinic resources, and navigation for PashuMitra",
    "version": "18.0.1.0.0",
    "category": "Pet Care Management",
    "author": "PashuMitra Team (JG University Hackathon)",
    "license": "AGPL-3",
    "depends": [
        "pet_care_management",
        "hr",
        "mail",
        "web",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "views/pashumitra_menus.xml",
        "views/res_partner_views.xml",
        "views/animal_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "demo": [
        "demo/pashumitra_demo.xml",
    ],
    "assets": {
        "web._assets_primary_variables": [
            (
                "before",
                "web/static/src/scss/primary_variables.scss",
                "pashumitra_core/static/src/scss/primary_variables.scss",
            ),
        ],
        "web.assets_backend": [
            "pashumitra_core/static/src/scss/pashumitra_theme.scss",
        ],
    },
    "installable": True,
    "application": True,
}
