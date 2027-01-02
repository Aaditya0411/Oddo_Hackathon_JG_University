from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PetVaccination(models.Model):
    _name = 'pet.vaccination'
    _description = 'Pet Vaccination Record'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'next_due_date asc, vaccination_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(
        string='Vaccination Ref',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        index=True,
    )
    vaccine_name = fields.Char(string='Vaccine Name', required=True, tracking=True, index=True)
    vaccine_type = fields.Selection(
        selection=[
            ('core', 'Core Vaccine'),
            ('non_core', 'Non-Core / Optional'),
            ('booster', 'Booster'),
            ('other', 'Other'),
        ],
        string='Vaccine Type',
        required=True,
        default='core',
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
    vet_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Veterinarian',
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
    )
    vaccination_date = fields.Date(
        string='Vaccination Date',
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    next_due_date = fields.Date(
        string='Next Due Date',
        index=True,
        tracking=True,
    )
    batch_number = fields.Char(string='Batch / Lot Number')
    certificate_file = fields.Binary(string='Certificate', attachment=True)
    certificate_filename = fields.Char(string='Certificate Filename')
    notes = fields.Text(string='Notes')
    state = fields.Selection(
        selection=[
            ('scheduled', 'Scheduled'),
            ('administered', 'Administered'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        required=True,
        default='administered',
        tracking=True,
    )
    due_status = fields.Selection(
        selection=[
            ('completed', 'No Next Due'),
            ('upcoming', 'Upcoming'),
            ('due_soon', 'Due Soon (30d)'),
            ('overdue', 'Overdue'),
        ],
        string='Due Status',
        compute='_compute_due_status',
        search='_search_due_status',
    )
    reminder_sent_at = fields.Datetime(string='Reminder Sent At', readonly=True, copy=False)
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    @api.depends('next_due_date', 'state')
    def _compute_due_status(self):
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=30)
        for rec in self:
            if rec.state == 'cancelled' or not rec.next_due_date:
                rec.due_status = 'completed'
            elif rec.next_due_date < today:
                rec.due_status = 'overdue'
            elif rec.next_due_date <= soon:
                rec.due_status = 'due_soon'
            else:
                rec.due_status = 'upcoming'

    def _search_due_status(self, operator, value):
        if operator != '=':
            return NotImplemented
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=30)
        if value == 'overdue':
            return [('state', '!=', 'cancelled'), ('next_due_date', '<', today)]
        if value == 'due_soon':
            return [('state', '!=', 'cancelled'), ('next_due_date', '>=', today), ('next_due_date', '<=', soon)]
        if value == 'upcoming':
            return [('state', '!=', 'cancelled'), ('next_due_date', '>', soon)]
        if value == 'completed':
            return ['|', ('state', '=', 'cancelled'), ('next_due_date', '=', False)]
        return [('id', '=', False)]

    @api.onchange('pet_id')
    def _onchange_pet_id(self):
        if self.pet_id:
            self.owner_id = self.pet_id.owner_id

    @api.constrains('pet_id', 'owner_id')
    def _check_pet_owner(self):
        for rec in self:
            if rec.pet_id and rec.owner_id and rec.pet_id.owner_id != rec.owner_id:
                raise ValidationError(_('Vaccination owner must match the pet owner.'))

    @api.constrains('vaccination_date', 'next_due_date')
    def _check_due_date(self):
        for rec in self:
            if rec.next_due_date and rec.vaccination_date and rec.next_due_date < rec.vaccination_date:
                raise ValidationError(_('Next due date cannot be earlier than the vaccination date.'))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('pet.vaccination') or _('New')
            if vals.get('pet_id') and not vals.get('owner_id'):
                vals['owner_id'] = self.env['pet.pet'].browse(vals['pet_id']).owner_id.id
        return vals_list

    def action_mark_administered(self):
        self.write({'state': 'administered'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    @api.model
    def _cron_send_vaccination_reminders(self):
        """Send reminder emails for vaccinations due within 14 days (duplicate-safe)."""
        today = fields.Date.context_today(self)
        horizon = today + timedelta(days=14)
        due = self.search([
            ('state', '!=', 'cancelled'),
            ('next_due_date', '>=', today),
            ('next_due_date', '<=', horizon),
            ('reminder_sent_at', '=', False),
        ])
        template = self.env.ref('pashumitra_medical.mail_template_vaccination_reminder', raise_if_not_found=False)
        for rec in due:
            if rec.owner_id.email and template:
                template.sudo().send_mail(rec.id, force_send=False)
                rec.sudo().reminder_sent_at = fields.Datetime.now()
