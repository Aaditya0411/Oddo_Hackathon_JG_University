from odoo import _, api, fields, models


class PetPet(models.Model):
    _inherit = 'pet.pet'

    medical_record_ids = fields.One2many('pet.medical.record', 'pet_id', string='Medical Records')
    prescription_ids = fields.One2many('pet.prescription', 'pet_id', string='Prescriptions')
    vaccination_ids = fields.One2many('pet.vaccination', 'pet_id', string='Vaccinations')
    weight_history_ids = fields.One2many('pet.weight.history', 'pet_id', string='Weight History')
    boarding_ids = fields.One2many('pet.boarding', 'pet_id', string='Boarding Stays')

    medical_record_count = fields.Integer(compute='_compute_medical_counts')
    vaccination_count = fields.Integer(compute='_compute_medical_counts')
    prescription_count = fields.Integer(compute='_compute_medical_counts')
    boarding_count = fields.Integer(compute='_compute_medical_counts')
    weight_history_count = fields.Integer(compute='_compute_medical_counts')

    def _compute_medical_counts(self):
        med = dict(self.env['pet.medical.record']._read_group([('pet_id', 'in', self.ids)], ['pet_id'], ['__count']))
        vac = dict(self.env['pet.vaccination']._read_group([('pet_id', 'in', self.ids)], ['pet_id'], ['__count']))
        rx = dict(self.env['pet.prescription']._read_group([('pet_id', 'in', self.ids)], ['pet_id'], ['__count']))
        brd = dict(self.env['pet.boarding']._read_group([('pet_id', 'in', self.ids)], ['pet_id'], ['__count']))
        wt = dict(self.env['pet.weight.history']._read_group([('pet_id', 'in', self.ids)], ['pet_id'], ['__count']))
        for pet in self:
            pet.medical_record_count = med.get(pet, 0)
            pet.vaccination_count = vac.get(pet, 0)
            pet.prescription_count = rx.get(pet, 0)
            pet.boarding_count = brd.get(pet, 0)
            pet.weight_history_count = wt.get(pet, 0)

    def _open_pet_related(self, model_name, title, view_mode='list,form'):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': title,
            'res_model': model_name,
            'view_mode': view_mode,
            'domain': [('pet_id', '=', self.id)],
            'context': {'default_pet_id': self.id, 'default_owner_id': self.owner_id.id},
        }

    def action_view_medical_records(self):
        return self._open_pet_related('pet.medical.record', _('Medical Records'))

    def action_view_vaccinations(self):
        return self._open_pet_related('pet.vaccination', _('Vaccinations'))

    def action_view_prescriptions(self):
        return self._open_pet_related('pet.prescription', _('Prescriptions'))

    def action_view_boarding(self):
        return self._open_pet_related('pet.boarding', _('Boarding Stays'))

    def action_view_weight_history(self):
        return self._open_pet_related('pet.weight.history', _('Weight History'))
