{
    'name': 'PashuMitra Medical & Boarding',
    'version': '20.0.1.0.0',
    'category': 'Services/Veterinary',
    'summary': 'Medical records, prescriptions, vaccinations, weight history, digital health cards, boarding, kennels, checklists, portal, and OWL 3 dashboard',
    'description': """
PashuMitra — Medical & Boarding Module (Member 3)
=================================================
Provides veterinary medical records, prescriptions (printable report),
vaccinations with due/overdue reminders, weight history synced to Core pet
profiles, digital health cards, boarding with advisory-lock kennel allocation,
feeding & medication checklists, boarding photos, customer portal sections,
and an OWL 3 dashboard.
    """,
    'author': 'PashuMitra Team (Member 3)',
    'license': 'LGPL-3',
    'depends': [
        'pashumitra_core',
        'pashumitra_appointment',
        'product',
    ],
    'data': [
        'data/ir_sequence_data.xml',
        'data/medical_data.xml',
        'data/mail_template_data.xml',
        'data/ir_cron_data.xml',
        'reports/prescription_report.xml',
        'reports/health_card_report.xml',
        'views/medical_record_views.xml',
        'views/prescription_views.xml',
        'views/vaccination_views.xml',
        'views/weight_history_views.xml',
        'views/kennel_views.xml',
        'views/boarding_views.xml',
        'views/pet_inherit_views.xml',
        'views/medical_dashboard_views.xml',
        'views/portal_templates.xml',
        'views/medical_menus.xml',
        'security/ir.access.csv',
    ],
    'assets': {
        'web.assets_backend': [
            'pashumitra_medical/static/src/js/dashboard.js',
            'pashumitra_medical/static/src/xml/dashboard.xml',
            'pashumitra_medical/static/src/scss/dashboard.scss',
        ],
    },
    'installable': True,
    'application': False,
    'sequence': 30,
}
