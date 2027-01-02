from odoo import _, api, fields, models


class PetPet(models.Model):
    _inherit = 'pet.pet'

    invoice_count = fields.Integer(compute='_compute_finance_counts')
    wellness_count = fields.Integer(compute='_compute_finance_counts')

    def _compute_finance_counts(self):
        inv = dict(self.env['account.move']._read_group(
            [('pet_id', 'in', self.ids), ('move_type', '=', 'out_invoice')], ['pet_id'], ['__count']
        ))
        wel = dict(self.env['pashumitra.wellness.subscription']._read_group(
            [('pet_id', 'in', self.ids)], ['pet_id'], ['__count']
        ))
        for pet in self:
            pet.invoice_count = inv.get(pet, 0)
            pet.wellness_count = wel.get(pet, 0)

    def action_view_invoices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Invoices'),
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('pet_id', '=', self.id), ('move_type', '=', 'out_invoice')],
            'context': {'default_move_type': 'out_invoice', 'default_partner_id': self.owner_id.id, 'default_pet_id': self.id},
        }

    def action_view_wellness_plans(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Wellness Plans'),
            'res_model': 'pashumitra.wellness.subscription',
            'view_mode': 'list,form',
            'domain': [('pet_id', '=', self.id)],
            'context': {'default_pet_id': self.id, 'default_owner_id': self.owner_id.id},
        }
