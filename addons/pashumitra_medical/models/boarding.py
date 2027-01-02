import hashlib

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

ACTIVE_BOARDING_STATES = ('confirmed', 'checked_in')

VALID_BOARDING_TRANSITIONS = {
    'draft': {'confirmed', 'cancelled'},
    'confirmed': {'checked_in', 'cancelled'},
    'checked_in': {'checked_out', 'cancelled'},
    'checked_out': set(),
    'cancelled': {'draft'},
}


def _kennel_lock_key(company_id: int, kennel_id: int) -> int:
    raw = f'pashumitra_kennel:{company_id}:{kennel_id}'.encode('utf-8')
    return int.from_bytes(hashlib.blake2b(raw, digest_size=8).digest(), byteorder='big', signed=True)


class PetBoarding(models.Model):
    _name = 'pet.boarding'
    _description = 'Pet Boarding Stay'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'check_in_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(
        string='Boarding Ref',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        index=True,
    )
    pet_id = fields.Many2one(
        comodel_name='pet.pet',
        string='Pet',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    owner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Owner',
        required=True,
        ondelete='restrict',
        index=True,
    )
    kennel_id = fields.Many2one(
        comodel_name='pet.kennel',
        string='Kennel / Suite',
        domain="[('company_id', '=', company_id), ('active', '=', True)]",
        index=True,
        tracking=True,
    )
    check_in_date = fields.Date(
        string='Check-in Date',
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    check_out_date = fields.Date(
        string='Check-out Date',
        required=True,
        tracking=True,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('checked_in', 'Checked In'),
            ('checked_out', 'Checked Out'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        required=True,
        default='draft',
        tracking=True,
        copy=False,
    )
    special_diet = fields.Text(string='Special Diet / Feeding Notes')
    emergency_instructions = fields.Text(string='Emergency Instructions')
    internal_notes = fields.Text(
        string='Internal Staff Notes',
        groups='pashumitra_core.group_pashumitra_staff',
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    feeding_ids = fields.One2many(
        comodel_name='pet.boarding.feeding',
        inverse_name='boarding_id',
        string='Feeding Checklist',
    )
    medication_ids = fields.One2many(
        comodel_name='pet.boarding.medication',
        inverse_name='boarding_id',
        string='Medication Checklist',
    )
    photo_ids = fields.One2many(
        comodel_name='pet.boarding.photo',
        inverse_name='boarding_id',
        string='Boarding Photos',
    )

    @api.onchange('pet_id')
    def _onchange_pet_id(self):
        if self.pet_id:
            self.owner_id = self.pet_id.owner_id

    @api.constrains('pet_id', 'owner_id')
    def _check_pet_owner(self):
        for rec in self:
            if rec.pet_id and rec.owner_id and rec.pet_id.owner_id != rec.owner_id:
                raise ValidationError(_('Boarding owner must match the pet owner.'))

    @api.constrains('check_in_date', 'check_out_date')
    def _check_dates(self):
        for rec in self:
            if rec.check_in_date and rec.check_out_date and rec.check_out_date < rec.check_in_date:
                raise ValidationError(_('Check-out date cannot be earlier than check-in date.'))

    def _validate_kennel_allocation(self):
        keys = sorted({
            _kennel_lock_key(rec.company_id.id, rec.kennel_id.id)
            for rec in self if rec.kennel_id and rec.state in ACTIVE_BOARDING_STATES
        })
        for key in keys:
            self.env.cr.execute('SELECT pg_advisory_xact_lock(%s)', (key,))

        for rec in self:
            if rec.state not in ACTIVE_BOARDING_STATES:
                continue
            if not rec.kennel_id:
                raise ValidationError(_('Please assign a kennel before confirming or checking in.'))
            domain = [
                ('id', '!=', rec.id),
                ('company_id', '=', rec.company_id.id),
                ('kennel_id', '=', rec.kennel_id.id),
                ('state', 'in', ACTIVE_BOARDING_STATES),
                ('check_in_date', '<=', rec.check_out_date),
                ('check_out_date', '>=', rec.check_in_date),
            ]
            local_hit = self.sudo().search(domain, limit=1)
            if local_hit:
                raise ValidationError(_(
                    'Kennel conflict: %(kennel)s is already allocated to %(ref)s.',
                    kennel=rec.kennel_id.display_name,
                    ref=local_hit.name,
                ))
            with self.env.registry.cursor() as chk_cr:
                chk_env = api.Environment(chk_cr, self.env.uid, self.env.context)
                remote_hit = chk_env['pet.boarding'].sudo().search(domain, limit=1)
                if remote_hit:
                    raise ValidationError(_(
                        'Kennel conflict: %(kennel)s is already allocated to %(ref)s.',
                        kennel=rec.kennel_id.display_name,
                        ref=remote_hit.name,
                    ))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('pet.boarding') or _('New')
            if vals.get('pet_id') and not vals.get('owner_id'):
                vals['owner_id'] = self.env['pet.pet'].browse(vals['pet_id']).owner_id.id
        return vals_list

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records.filtered(lambda r: r.state in ACTIVE_BOARDING_STATES)._validate_kennel_allocation()
        return records

    def write(self, vals):
        if 'state' in vals:
            target = vals['state']
            for rec in self:
                if target != rec.state and target not in VALID_BOARDING_TRANSITIONS.get(rec.state, set()):
                    raise UserError(_('Invalid boarding transition from %(old)s to %(new)s.', old=rec.state, new=target))
        res = super().write(vals)
        if {'kennel_id', 'check_in_date', 'check_out_date', 'state'} & set(vals):
            self.filtered(lambda r: r.state in ACTIVE_BOARDING_STATES)._validate_kennel_allocation()
        return res

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_check_in(self):
        self.write({'state': 'checked_in'})

    def action_check_out(self):
        self.write({'state': 'checked_out'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})


class PetBoardingFeeding(models.Model):
    _name = 'pet.boarding.feeding'
    _description = 'Boarding Feeding Checklist Item'
    _order = 'feed_date desc, meal_slot, id'
    _check_company_auto = True

    boarding_id = fields.Many2one('pet.boarding', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one('res.company', related='boarding_id.company_id', store=True, related_sudo=False)
    feed_date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    meal_slot = fields.Selection(
        selection=[('morning', 'Morning'), ('afternoon', 'Afternoon'), ('evening', 'Evening')],
        string='Meal',
        required=True,
        default='morning',
    )
    food_details = fields.Char(string='Food & Portion', required=True)
    is_done = fields.Boolean(string='Completed', default=False)
    completed_by_id = fields.Many2one('res.users', string='Completed By', readonly=True)
    notes = fields.Char(string='Notes')

    def action_mark_done(self):
        self.write({'is_done': True, 'completed_by_id': self.env.user.id})


class PetBoardingMedication(models.Model):
    _name = 'pet.boarding.medication'
    _description = 'Boarding Medication Checklist Item'
    _order = 'med_date desc, id'
    _check_company_auto = True

    boarding_id = fields.Many2one('pet.boarding', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one('res.company', related='boarding_id.company_id', store=True, related_sudo=False)
    med_date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    medicine_name = fields.Char(string='Medicine', required=True)
    dosage = fields.Char(string='Dosage', required=True)
    time_slot = fields.Char(string='Scheduled Time', help='e.g. 08:00 AM, 08:00 PM')
    is_given = fields.Boolean(string='Administered', default=False)
    given_by_id = fields.Many2one('res.users', string='Administered By', readonly=True)
    notes = fields.Char(string='Notes')

    def action_mark_given(self):
        self.write({'is_given': True, 'given_by_id': self.env.user.id})


class PetBoardingPhoto(models.Model):
    _name = 'pet.boarding.photo'
    _description = 'Boarding Photo Update'
    _order = 'taken_at desc, id desc'
    _check_company_auto = True

    boarding_id = fields.Many2one('pet.boarding', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one('res.company', related='boarding_id.company_id', store=True, related_sudo=False)
    owner_id = fields.Many2one('res.partner', related='boarding_id.owner_id', store=True, related_sudo=False)
    caption = fields.Char(string='Caption', required=True)
    image = fields.Binary(string='Photo', attachment=True, required=True)
    filename = fields.Char(string='Filename')
    taken_at = fields.Datetime(string='Taken At', default=fields.Datetime.now, readonly=True)
    is_portal_visible = fields.Boolean(string='Share on Portal', default=True)
