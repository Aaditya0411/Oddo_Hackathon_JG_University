from odoo import fields, models


class PetKennel(models.Model):
    _name = 'pet.kennel'
    _description = 'Boarding Kennel / Suite'
    _order = 'kennel_type, code, id'
    _check_company_auto = True

    name = fields.Char(string='Kennel Name', required=True, index=True)
    code = fields.Char(string='Code', required=True, index=True)
    kennel_type = fields.Selection(
        selection=[
            ('small', 'Small Dog Kennel'),
            ('medium', 'Medium Dog Kennel'),
            ('large', 'Large Dog Kennel'),
            ('cat_suite', 'Cat Suite'),
            ('isolation', 'Isolation / Medical'),
        ],
        string='Type',
        required=True,
        default='medium',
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
        'A kennel with this code already exists in this company.',
    )
