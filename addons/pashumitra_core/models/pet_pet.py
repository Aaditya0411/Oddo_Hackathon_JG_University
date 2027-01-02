from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PetPet(models.Model):
    _name = 'pet.pet'
    _description = 'Pet Profile'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'portal.mixin', 'image.mixin']
    _order = 'name, id'
    _rec_names_search = ('name', 'pet_code', 'microchip_number')
    _check_company_auto = True

    pet_code = fields.Char(
        string='Pet Code',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        index=True,
    )
    name = fields.Char(
        string='Pet Name',
        required=True,
        tracking=True,
        index=True,
    )
    owner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Owner',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    registration_date = fields.Date(
        string='Registration Date',
        default=fields.Date.context_today,
        readonly=True,
        copy=False,
    )
    species = fields.Selection(
        selection=[
            ('dog', 'Dog'),
            ('cat', 'Cat'),
            ('bird', 'Bird'),
            ('rabbit', 'Rabbit'),
            ('reptile', 'Reptile'),
            ('other', 'Other'),
        ],
        string='Species',
        required=True,
        tracking=True,
    )
    breed = fields.Char(
        string='Breed',
        tracking=True,
    )
    gender = fields.Selection(
        selection=[
            ('male', 'Male'),
            ('female', 'Female'),
            ('unknown', 'Unknown'),
        ],
        string='Gender',
        default='unknown',
        required=True,
    )
    is_neutered = fields.Boolean(
        string='Neutered / Spayed',
        default=False,
    )
    date_of_birth = fields.Date(
        string='Date of Birth',
    )
    age_display = fields.Char(
        string='Age',
        compute='_compute_age_display',
    )
    weight = fields.Float(
        string='Weight (kg)',
        digits=(6, 2),
        help='Latest recorded weight in kilograms.',
    )
    color = fields.Char(
        string='Color / Markings',
    )
    microchip_number = fields.Char(
        string='Microchip Number',
        copy=False,
        index='btree_not_null',
        tracking=True,
    )
    allergies = fields.Text(
        string='Allergies',
        help='Known food, medication, or environmental allergies.',
    )
    temperament = fields.Selection(
        selection=[
            ('calm', 'Calm'),
            ('friendly', 'Friendly'),
            ('shy', 'Shy'),
            ('anxious', 'Anxious'),
            ('reactive', 'Reactive'),
        ],
        string='Temperament',
        default='friendly',
        required=True,
        tracking=True,
        help='Behavioral indicator used by clinic and grooming teams for safe handling.',
    )
    is_reactive = fields.Boolean(
        string='Reactive Pet',
        compute='_compute_is_reactive',
        store=True,
        help='Derived flag for reactive pets requiring senior handling.',
    )
    special_care_instructions = fields.Text(
        string='Special Care Instructions',
    )
    internal_notes = fields.Text(
        string='Internal Veterinary Notes',
        groups='pashumitra_core.group_pashumitra_vet,pashumitra_core.group_pashumitra_manager',
        help='Confidential veterinary notes. Never exposed to the customer portal.',
    )
    document_ids = fields.One2many(
        comodel_name='pet.document',
        inverse_name='pet_id',
        string='Documents',
    )
    document_count = fields.Integer(
        string='Document Count',
        compute='_compute_document_count',
    )
    active = fields.Boolean(
        string='Active',
        default=True,
    )

    _check_weight_non_negative = models.Constraint(
        'CHECK(weight >= 0)',
        'Pet weight cannot be negative.',
    )
    _unique_microchip_company = models.UniqueIndex(
        '(microchip_number, company_id) WHERE microchip_number IS NOT NULL',
        'A pet with this microchip number already exists in this company.',
    )

    @api.depends('temperament')
    def _compute_is_reactive(self):
        for pet in self:
            pet.is_reactive = pet.temperament == 'reactive'

    @api.depends('document_ids')
    def _compute_document_count(self):
        counts = dict(
            self.env['pet.document']._read_group(
                domain=[('pet_id', 'in', self.ids)],
                groupby=['pet_id'],
                aggregates=['__count'],
            )
        )
        for pet in self:
            pet.document_count = counts.get(pet, 0)

    @api.depends('date_of_birth')
    def _compute_age_display(self):
        today = fields.Date.context_today(self)
        for pet in self:
            if not pet.date_of_birth or pet.date_of_birth > today:
                pet.age_display = False
                continue
            delta = relativedelta(today, pet.date_of_birth)
            parts = []
            if delta.years:
                parts.append(_('%(count)s yr', count=delta.years) if delta.years == 1 else _('%(count)s yrs', count=delta.years))
            if delta.months:
                parts.append(_('%(count)s mo', count=delta.months) if delta.months == 1 else _('%(count)s mos', count=delta.months))
            if not parts:
                days = max(delta.days, 0)
                parts.append(_('%(count)s day', count=days) if days == 1 else _('%(count)s days', count=days))
            pet.age_display = ' '.join(parts)

    def _compute_access_url(self):
        super()._compute_access_url()
        for pet in self:
            pet.access_url = f'/my/pets/{pet.id}'

    @api.constrains('date_of_birth')
    def _check_date_of_birth(self):
        today = fields.Date.context_today(self)
        for pet in self:
            if pet.date_of_birth and pet.date_of_birth > today:
                raise ValidationError(_('Date of birth cannot be in the future.'))

    @api.constrains('weight')
    def _check_weight(self):
        for pet in self:
            if pet.weight < 0:
                raise ValidationError(_('Pet weight cannot be negative.'))

    @staticmethod
    def _normalize_microchip(value):
        if not value:
            return False
        normalized = value.strip().upper()
        return normalized or False

    def _mark_owners_flag(self, owners):
        """Ensure linked partners are flagged as pet owners.

        Uses sudo on the single boolean field because clinical roles (e.g. Vet)
        have read-only access on res.partner when creating or updating a pet.
        """
        unflagged = owners.filtered(lambda p: not p.is_pet_owner)
        if unflagged:
            unflagged.sudo().write({'is_pet_owner': True})

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('pet_code', _('New')) == _('New'):
                vals['pet_code'] = self.env['ir.sequence'].next_by_code('pet.pet') or _('New')
            if 'microchip_number' in vals:
                vals['microchip_number'] = self._normalize_microchip(vals['microchip_number'])
        return vals_list

    @api.model_create_multi
    def create(self, vals_list):
        pets = super().create(vals_list)
        self._mark_owners_flag(pets.owner_id)
        return pets

    def write(self, vals):
        if 'microchip_number' in vals:
            vals = dict(vals, microchip_number=self._normalize_microchip(vals['microchip_number']))
        res = super().write(vals)
        if 'owner_id' in vals:
            self._mark_owners_flag(self.owner_id)
        return res

    def action_view_owner(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pet Owner'),
            'res_model': 'res.partner',
            'res_id': self.owner_id.id,
            'view_mode': 'form',
        }

    def action_view_documents(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pet Documents'),
            'res_model': 'pet.document',
            'view_mode': 'list,form',
            'domain': [('pet_id', '=', self.id)],
            'context': {
                'default_pet_id': self.id,
            },
        }

    def _get_portal_pet_sections(self):
        """Extension hook for Appointment, Medical, and Finance portal sections."""
        self.ensure_one()
        return []
