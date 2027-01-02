{
    'name': 'PashuMitra Appointments & Grooming',
    'version': '20.0.1.0.0',
    'category': 'Services/Veterinary',
    'summary': 'Veterinary appointments, grooming services, availability, emergency walk-ins, reactive pet reassignment, reminders, portal, and OWL 3 dashboard',
    'description': """
PashuMitra — Appointments & Grooming Module (Member 2)
======================================================
Provides consultation & grooming appointment scheduling, room/bay allocation,
staff availability, transaction-safe double-booking prevention using PostgreSQL
advisory locks, emergency walk-ins, reactive pet senior groomer reassignment,
timezone-aware reminders with deduplication, customer portal sections, and an
OWL 3 dashboard.
    """,
    'author': 'PashuMitra Team (Member 2)',
    'license': 'LGPL-3',
    'depends': [
        'pashumitra_core',
        'calendar',
    ],
    'data': [
        'data/ir_sequence_data.xml',
        'data/appointment_data.xml',
        'data/mail_template_data.xml',
        'data/ir_cron_data.xml',
        'data/portal_entry_data.xml',
        'views/clinic_resource_views.xml',
        'views/grooming_service_views.xml',
        'views/staff_availability_views.xml',
        'views/res_users_views.xml',
        'views/appointment_views.xml',
        'views/pet_partner_inherit_views.xml',
        'views/appointment_dashboard_views.xml',
        'views/portal_templates.xml',
        'views/appointment_menus.xml',
        'security/ir.access.csv',
    ],
    'assets': {
        'web.assets_backend': [
            'pashumitra_appointment/static/src/dashboard/dashboard.js',
            'pashumitra_appointment/static/src/dashboard/dashboard.xml',
            'pashumitra_appointment/static/src/dashboard/dashboard.scss',
        ],
    },
    'installable': True,
    'application': False,
    'sequence': 20,
}
