from odoo import fields, models


class PashumitraClinicResource(models.Model):
    _name = 'pashumitra.clinic.resource'
    _description = 'Consultation Room / Grooming Bay'
    _order = 'resource_type, name, id'
    _check_company_auto = True

    name = fields.Char(string='Name', required=True, index=True)
    code = fields.Char(string='Code', required=True, index=True)
    resource_type = fields.Selection(
        selection=[
            ('consultation_room', 'Consultation Room'),
            ('grooming_bay', 'Grooming Bay'),
        ],
        string='Type',
        required=True,
        default='consultation_room',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(string='Active', default=True)
    notes = fields.Text(string='Notes')

    _unique_code_company = models.UniqueIndex(
        '(code, company_id)',
        'A room or grooming bay with this code already exists in this company.',
    )
