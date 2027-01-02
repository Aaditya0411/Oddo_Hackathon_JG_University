{
    'name': 'PashuMitra Core',
    'version': '20.0.1.0.0',
    'category': 'Services/Veterinary',
    'summary': 'Core architecture, pet owners, pets, documents, enquiries, CRM, portal, and dashboard for PashuMitra',
    'description': """
PashuMitra — Pet Care & Veterinary Clinic Management System (Core Module)
=========================================================================
Provides shared clinic roles, pet owner extensions on res.partner,
pet profile management, document management, customer enquiries with
deduplicated conversion and CRM integration, extensible customer portal,
and an OWL clinic dashboard with integration hooks for Appointment,
Medical, and Finance modules.
    """,
    'author': 'PashuMitra Team (Member 1)',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'contacts',
        'portal',
        'crm',
    ],
    'data': [
        'security/pashumitra_security.xml',
        'data/ir_sequence_data.xml',
        'data/portal_entry_data.xml',
        'views/pet_document_views.xml',
        'views/pet_pet_views.xml',
        'views/res_partner_views.xml',
        'views/pashumitra_enquiry_views.xml',
        'views/pashumitra_dashboard_views.xml',
        'views/portal_templates.xml',
        'views/pashumitra_menus.xml',
        'security/ir.access.csv',
    ],
    'assets': {
        'web.assets_backend': [
            'pashumitra_core/static/src/dashboard/dashboard.js',
            'pashumitra_core/static/src/dashboard/dashboard.xml',
            'pashumitra_core/static/src/dashboard/dashboard.scss',
        ],
    },
    'installable': True,
    'application': True,
    'sequence': 10,
}
