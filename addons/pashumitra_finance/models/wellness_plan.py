from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class PashumitraWellnessPlan(models.Model):
    _name = 'pashumitra.wellness.plan'
    _description = 'Pet Wellness Plan / Package'
    _order = 'name, id'
    _check_company_auto = True

    name = fields.Char(string='Plan Name', required=True, index=True)
    code = fields.Char(string='Code', required=True, index=True)
    duration_days = fields.Integer(string='Validity (Days)', required=True, default=365)
    total_sessions = fields.Integer(string='Included Visits / Sessions', required=True, default=6)
    price = fields.Monetary(string='Package Price', required=True, currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', required=True, default=lambda self: self.env.company.currency_id)
    tax_id = fields.Many2one('account.tax', string='GST Tax', domain="[('type_tax_use', '=', 'sale')]")
    description = fields.Text(string='Included Benefits')
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company, index=True)
    active = fields.Boolean(default=True)

    _check_positive = models.Constraint(
        'CHECK(duration_days > 0 AND total_sessions > 0 AND price >= 0)',
        'Plan duration and sessions must be positive, and price cannot be negative.',
    )
    _unique_code_company = models.UniqueIndex(
        '(code, company_id)',
        'A wellness plan with this code already exists in this company.',
    )


class PashumitraWellnessSubscription(models.Model):
    _name = 'pashumitra.wellness.subscription'
    _description = 'Customer Wellness Plan Subscription'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'portal.mixin']
    _order = 'start_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(
        string='Subscription Ref',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        index=True,
    )
    plan_id = fields.Many2one('pashumitra.wellness.plan', string='Wellness Plan', required=True, ondelete='restrict')
    owner_id = fields.Many2one('res.partner', string='Owner', required=True, ondelete='restrict', index=True)
    pet_id = fields.Many2one('pet.pet', string='Pet', required=True, ondelete='restrict', index=True)
    start_date = fields.Date(string='Start Date', required=True, default=fields.Date.context_today)
    expiry_date = fields.Date(string='Expiry Date', compute='_compute_expiry_date', store=True, index=True)
    total_sessions = fields.Integer(string='Total Sessions', required=True)
    used_sessions = fields.Integer(string='Used Sessions', compute='_compute_sessions', store=True)
    remaining_sessions = fields.Integer(string='Remaining Sessions', compute='_compute_sessions', store=True)
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('active', 'Active'),
            ('exhausted', 'Exhausted'),
            ('expired', 'Expired'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        required=True,
        default='draft',
        tracking=True,
        copy=False,
    )
    invoice_id = fields.Many2one('account.move', string='Customer Invoice', readonly=True, copy=False, ondelete='set null')
    usage_ids = fields.One2many('pashumitra.wellness.usage', 'subscription_id', string='Usage History')
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company, index=True)

    @api.depends('start_date', 'plan_id.duration_days')
    def _compute_expiry_date(self):
        for sub in self:
            if sub.start_date and sub.plan_id:
                sub.expiry_date = sub.start_date + timedelta(days=sub.plan_id.duration_days)
            else:
                sub.expiry_date = False

    @api.depends('usage_ids', 'total_sessions')
    def _compute_sessions(self):
        for sub in self:
            used = len(sub.usage_ids)
            sub.used_sessions = used
            sub.remaining_sessions = max(sub.total_sessions - used, 0)

    @api.onchange('pet_id')
    def _onchange_pet_id(self):
        if self.pet_id:
            self.owner_id = self.pet_id.owner_id

    @api.onchange('plan_id')
    def _onchange_plan_id(self):
        if self.plan_id:
            self.total_sessions = self.plan_id.total_sessions

    @api.constrains('pet_id', 'owner_id')
    def _check_pet_owner(self):
        for sub in self:
            if sub.pet_id and sub.owner_id and sub.pet_id.owner_id != sub.owner_id:
                raise ValidationError(_('Subscription owner must match the pet owner.'))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('pashumitra.wellness.subscription') or _('New')
            if vals.get('pet_id') and not vals.get('owner_id'):
                vals['owner_id'] = self.env['pet.pet'].browse(vals['pet_id']).owner_id.id
            if vals.get('plan_id') and not vals.get('total_sessions'):
                vals['total_sessions'] = self.env['pashumitra.wellness.plan'].browse(vals['plan_id']).total_sessions
        return vals_list

    def action_activate(self):
        for sub in self:
            if sub.state != 'draft':
                raise UserError(_('Only draft subscriptions can be activated.'))
            sub.state = 'active'

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_consume_session(self, description=None):
        """Row-locked atomic session consumption preventing over-usage."""
        self.ensure_one()
        self.env.cr.execute('SELECT id FROM pashumitra_wellness_subscription WHERE id = %s FOR UPDATE', (self.id,))
        self.invalidate_recordset(['state', 'used_sessions', 'remaining_sessions', 'expiry_date'])

        today = fields.Date.context_today(self)
        if self.expiry_date and self.expiry_date < today:
            self.state = 'expired'
            raise UserError(_('This wellness plan expired on %s.', self.expiry_date))
        if self.state != 'active':
            raise UserError(_('Cannot consume session: subscription status is %s.', self.state))
        if self.remaining_sessions <= 0:
            self.state = 'exhausted'
            raise UserError(_('All included sessions for %s have already been used.', self.name))

        self.env['pashumitra.wellness.usage'].create({
            'subscription_id': self.id,
            'description': description or _('Clinic Visit / Package Session'),
        })
        self.invalidate_recordset(['usage_ids', 'used_sessions', 'remaining_sessions'])
        if self.remaining_sessions <= 0:
            self.state = 'exhausted'
        self.message_post(body=_('Consumed 1 wellness session. Remaining: %s.', self.remaining_sessions))

    def action_create_invoice(self):
        """Create a real Odoo customer invoice (account.move) for this wellness plan."""
        self.ensure_one()
        if self.invoice_id:
            raise UserError(_('An invoice is already linked to this subscription: %s', self.invoice_id.name))
        tax_ids = [(6, 0, [self.plan_id.tax_id.id])] if self.plan_id.tax_id else []
        move = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.owner_id.id,
            'pet_id': self.pet_id.id,
            'pashumitra_bill_category': 'package',
            'wellness_subscription_id': self.id,
            'company_id': self.company_id.id,
            'invoice_line_ids': [(0, 0, {
                'name': f'{self.plan_id.name} ({self.name}) for {self.pet_id.name}',
                'quantity': 1.0,
                'price_unit': self.plan_id.price,
                'tax_ids': tax_ids,
            })],
        })
        self.invoice_id = move.id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Customer Invoice'),
            'res_model': 'account.move',
            'res_id': move.id,
            'view_mode': 'form',
        }

    @api.model
    def _cron_expire_wellness_plans(self):
        today = fields.Date.context_today(self)
        overdue = self.search([('state', '=', 'active'), ('expiry_date', '<', today)])
        if overdue:
            overdue.write({'state': 'expired'})


class PashumitraWellnessUsage(models.Model):
    _name = 'pashumitra.wellness.usage'
    _description = 'Wellness Plan Session Usage Log'
    _order = 'used_date desc, id desc'
    _check_company_auto = True

    subscription_id = fields.Many2one('pashumitra.wellness.subscription', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one('res.company', related='subscription_id.company_id', store=True, related_sudo=False)
    owner_id = fields.Many2one('res.partner', related='subscription_id.owner_id', store=True, related_sudo=False)
    used_date = fields.Datetime(string='Used At', default=fields.Datetime.now, readonly=True)
    description = fields.Char(string='Description', required=True)
    recorded_by_id = fields.Many2one('res.users', string='Recorded By', default=lambda self: self.env.user, readonly=True)
