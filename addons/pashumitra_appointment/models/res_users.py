from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    pashumitra_is_senior_groomer = fields.Boolean(
        string='Senior Groomer (Reactive Pets)',
        default=False,
        help='Eligible to handle reactive or high-anxiety pets during grooming appointments.',
    )
    pashumitra_specialty = fields.Char(
        string='Clinic Specialty',
        help='Optional specialty tag (e.g., Surgery, Dermatology, Feline Grooming).',
    )
