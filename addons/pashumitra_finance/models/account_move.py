from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    pet_id = fields.Many2one(
        comodel_name='pet.pet',
        string='Pet',
        ondelete='set null',
        index='btree_not_null',
    )
    pashumitra_bill_category = fields.Selection(
        selection=[
            ('mixed', 'Mixed / Clinic Visit'),
            ('vet_healthcare', 'Veterinary Healthcare'),
            ('pharmacy', 'Pharmacy'),
            ('grooming', 'Grooming'),
            ('boarding', 'Boarding'),
            ('package', 'Wellness Package'),
        ],
        string='Clinic Billing Category',
        default='mixed',
    )
    wellness_subscription_id = fields.Many2one(
        comodel_name='pashumitra.wellness.subscription',
        string='Wellness Plan',
        ondelete='set null',
        index='btree_not_null',
    )
