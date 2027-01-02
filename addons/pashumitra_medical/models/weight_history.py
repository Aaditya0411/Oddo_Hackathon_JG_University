from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PetWeightHistory(models.Model):
    _name = 'pet.weight.history'
    _description = 'Pet Weight History'
    _order = 'recorded_date desc, id desc'
    _check_company_auto = True

    pet_id = fields.Many2one(
        comodel_name='pet.pet',
        string='Pet',
        required=True,
        ondelete='cascade',
        index=True,
    )
    owner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Owner',
        related='pet_id.owner_id',
        store=True,
        related_sudo=False,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        related='pet_id.company_id',
        store=True,
        related_sudo=False,
    )
    recorded_date = fields.Date(
        string='Recorded Date',
        required=True,
        default=fields.Date.context_today,
        index=True,
    )
    weight_kg = fields.Float(string='Weight (kg)', digits=(6, 2), required=True)
    recorded_by_id = fields.Many2one(
        comodel_name='res.users',
        string='Recorded By',
        default=lambda self: self.env.user,
        readonly=True,
    )
    notes = fields.Char(string='Notes')

    _check_weight_positive = models.Constraint(
        'CHECK(weight_kg > 0)',
        'Recorded weight must be greater than zero.',
    )

    @api.constrains('weight_kg')
    def _check_weight_positive_py(self):
        for rec in self:
            if rec.weight_kg <= 0:
                raise ValidationError(_('Recorded weight must be greater than zero.'))

    def _sync_pet_latest_weight(self, pets):
        for pet in pets:
            latest = self.sudo().search([('pet_id', '=', pet.id)], order='recorded_date desc, id desc', limit=1)
            if latest:
                # Narrow sudo to keep Core pet.pet.weight synchronized when Caretaker/Vet logs weight.
                pet.sudo().write({'weight': latest.weight_kg})

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        self._sync_pet_latest_weight(records.pet_id)
        return records

    def write(self, vals):
        res = super().write(vals)
        if {'weight_kg', 'recorded_date', 'pet_id'} & set(vals):
            self._sync_pet_latest_weight(self.pet_id)
        return res
