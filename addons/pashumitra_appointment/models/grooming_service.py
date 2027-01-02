from odoo import fields, models


class PashumitraGroomingService(models.Model):
    _name = 'pashumitra.grooming.service'
    _description = 'Grooming Service'
    _order = 'name, id'
    _check_company_auto = True

    name = fields.Char(string='Service Name', required=True, index=True)
    code = fields.Char(string='Code', required=True, index=True)
    duration_hours = fields.Float(
        string='Default Duration (hrs)',
        default=1.0,
        required=True,
    )
    suitable_for_reactive = fields.Boolean(
        string='Suitable for Reactive Pets',
        default=True,
        help='Indicates whether this service can be safely performed for reactive pets.',
    )
    description = fields.Text(string='Description')
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(string='Active', default=True)

    _check_duration_positive = models.Constraint(
        'CHECK(duration_hours > 0)',
        'Grooming service duration must be positive.',
    )
    _unique_code_company = models.UniqueIndex(
        '(code, company_id)',
        'A grooming service with this code already exists in this company.',
    )
