from odoo import _, api, fields, models


class PetPet(models.Model):
    _inherit = 'pet.pet'

    appointment_ids = fields.One2many(
        comodel_name='pashumitra.appointment',
        inverse_name='pet_id',
        string='Appointments',
    )
    appointment_count = fields.Integer(
        string='Appointment Count',
        compute='_compute_appointment_count',
    )

    @api.depends('appointment_ids')
    def _compute_appointment_count(self):
        counts = dict(
            self.env['pashumitra.appointment']._read_group(
                domain=[('pet_id', 'in', self.ids)],
                groupby=['pet_id'],
                aggregates=['__count'],
            )
        )
        for pet in self:
            pet.appointment_count = counts.get(pet, 0)

    def action_view_appointments(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Appointments'),
            'res_model': 'pashumitra.appointment',
            'view_mode': 'list,calendar,form',
            'domain': [('pet_id', '=', self.id)],
            'context': {
                'default_pet_id': self.id,
                'default_owner_id': self.owner_id.id,
            },
        }


class ResPartner(models.Model):
    _inherit = 'res.partner'

    appointment_ids = fields.One2many(
        comodel_name='pashumitra.appointment',
        inverse_name='owner_id',
        string='Appointments',
    )
    appointment_count = fields.Integer(
        string='Appointment Count',
        compute='_compute_appointment_count',
    )

    @api.depends('appointment_ids')
    def _compute_appointment_count(self):
        counts = dict(
            self.env['pashumitra.appointment']._read_group(
                domain=[('owner_id', 'in', self.ids)],
                groupby=['owner_id'],
                aggregates=['__count'],
            )
        )
        for partner in self:
            partner.appointment_count = counts.get(partner, 0)

    def action_view_appointments(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Appointments'),
            'res_model': 'pashumitra.appointment',
            'view_mode': 'list,calendar,form',
            'domain': [('owner_id', '=', self.id)],
            'context': {
                'default_owner_id': self.id,
            },
        }
