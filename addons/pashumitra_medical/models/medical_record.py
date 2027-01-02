from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

VALID_MED_TRANSITIONS = {
    'draft': {'confirmed', 'cancelled'},
    'confirmed': {'completed', 'cancelled'},
    'completed': set(),
    'cancelled': {'draft'},
}


class PetMedicalRecord(models.Model):
    _name = 'pet.medical.record'
    _description = 'Pet Medical Record'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'visit_date desc, id desc'
    _rec_names_search = ('name', 'pet_id', 'owner_id', 'diagnosis')
    _check_company_auto = True

    name = fields.Char(
        string='Medical Reference',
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
    vet_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Veterinarian',
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
        index=True,
        tracking=True,
    )
    appointment_id = fields.Many2one(
        comodel_name='pashumitra.appointment',
        string='Appointment Reference',
        ondelete='set null',
        index='btree_not_null',
    )
    visit_date = fields.Date(
        string='Visit Date',
        required=True,
        default=fields.Date.context_today,
        index=True,
        tracking=True,
    )
    symptoms = fields.Text(string='Symptoms')
    diagnosis = fields.Text(string='Diagnosis', tracking=True)
    treatment = fields.Text(string='Treatment Plan')
    clinical_observations = fields.Text(string='Clinical Observations')
    follow_up_date = fields.Date(string='Follow-up Date', index=True)
    attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        string='Attachments',
    )
    internal_notes = fields.Text(
        string='Internal Veterinary Notes',
        groups='pashumitra_core.group_pashumitra_vet,pashumitra_core.group_pashumitra_manager',
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        required=True,
        default='draft',
        tracking=True,
        copy=False,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    prescription_ids = fields.One2many(
        comodel_name='pet.prescription',
        inverse_name='medical_record_id',
        string='Prescriptions',
    )
    prescription_count = fields.Integer(
        string='Prescription Count',
        compute='_compute_prescription_count',
    )

    @api.depends('prescription_ids')
    def _compute_prescription_count(self):
        counts = dict(
            self.env['pet.prescription']._read_group(
                domain=[('medical_record_id', 'in', self.ids)],
                groupby=['medical_record_id'],
                aggregates=['__count'],
            )
        )
        for rec in self:
            rec.prescription_count = counts.get(rec, 0)

    @api.onchange('pet_id')
    def _onchange_pet_id(self):
        if self.pet_id:
            self.owner_id = self.pet_id.owner_id

    @api.onchange('appointment_id')
    def _onchange_appointment_id(self):
        if self.appointment_id:
            self.pet_id = self.appointment_id.pet_id
            self.owner_id = self.appointment_id.owner_id
            if self.appointment_id.staff_user_id:
                self.vet_user_id = self.appointment_id.staff_user_id

    @api.constrains('pet_id', 'owner_id')
    def _check_pet_owner(self):
        for rec in self:
            if rec.pet_id and rec.owner_id and rec.pet_id.owner_id != rec.owner_id:
                raise ValidationError(_('Owner must match the registered owner of the selected pet.'))

    @api.constrains('visit_date', 'follow_up_date')
    def _check_follow_up_date(self):
        for rec in self:
            if rec.follow_up_date and rec.visit_date and rec.follow_up_date < rec.visit_date:
                raise ValidationError(_('Follow-up date cannot be earlier than the visit date.'))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('pet.medical.record') or _('New')
            if vals.get('pet_id') and not vals.get('owner_id'):
                vals['owner_id'] = self.env['pet.pet'].browse(vals['pet_id']).owner_id.id
        return vals_list

    def write(self, vals):
        if 'state' in vals:
            target = vals['state']
            for rec in self:
                if target != rec.state and target not in VALID_MED_TRANSITIONS.get(rec.state, set()):
                    raise UserError(_('Invalid medical record transition from %(old)s to %(new)s.', old=rec.state, new=target))
        return super().write(vals)

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_complete(self):
        self.write({'state': 'completed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})

    def action_view_prescriptions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Prescriptions'),
            'res_model': 'pet.prescription',
            'view_mode': 'list,form',
            'domain': [('medical_record_id', '=', self.id)],
            'context': {
                'default_medical_record_id': self.id,
                'default_pet_id': self.pet_id.id,
                'default_owner_id': self.owner_id.id,
                'default_vet_user_id': self.vet_user_id.id,
            },
        }
