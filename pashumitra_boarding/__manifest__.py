{
    "name": "PashuMitra Boarding",
    "summary": "Pet boarding stays, 12 kennels (8 dogs & 4 cats), overlap prevention, availability kanban/calendar, daily care logs, and billing",
    "version": "18.0.1.0.0",
    "category": "Pet Care Management",
    "author": "PashuMitra Team (JG University Hackathon)",
    "license": "AGPL-3",
    "depends": [
        "pashumitra_core",
        "sale_management",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "data/boarding_data.xml",
        "data/ir_cron_data.xml",
        "views/pet_kennel_views.xml",
        "views/pet_boarding_views.xml",
        "views/animal_views.xml",
        "views/boarding_menus.xml",
    ],
    "demo": [
        "demo/boarding_demo.xml",
    ],
    "installable": True,
    "application": False,
}
