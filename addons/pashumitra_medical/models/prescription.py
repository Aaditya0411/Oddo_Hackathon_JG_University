from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class PetPrescription(models.Model):
    _name = 'pet.prescription'
    _description = 'Pet Prescription'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'prescribed_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(
        string='Prescription Ref',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        index=True,
    )
    medical_record_id = fields.Many2one(
        comodel_name='pet.medical.record',
        string='Medical Record',
        ondelete='set null',
        index='btree_not_null',
    )
    pet_id = fields.Many2one(
        comodel_name='pet.pet',
        string='Pet',
        required=True,
        ondelete='restrict',
        index=True,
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
        string='Prescribing Veterinarian',
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
    )
    prescribed_date = fields.Date(
        string='Date',
        required=True,
        default=fields.Date.context_today,
    )
    line_ids = fields.One2many(
        comodel_name='pet.prescription.line',
        inverse_name='prescription_id',
        string='Medicines',
    )
    notes = fields.Text(string='Owner Instructions')
    internal_notes = fields.Text(
        string='Internal Notes',
        groups='pashumitra_core.group_pashumitra_vet,pashumitra_core.group_pashumitra_manager',
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('issued', 'Issued'),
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

    @api.onchange('pet_id')
    def _onchange_pet_id(self):
        if self.pet_id:
            self.owner_id = self.pet_id.owner_id

    @api.constrains('pet_id', 'owner_id')
    def _check_pet_owner(self):
        for rec in self:
            if rec.pet_id and rec.owner_id and rec.pet_id.owner_id != rec.owner_id:
                raise ValidationError(_('Prescription owner must match the pet owner.'))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('pet.prescription') or _('New')
            if vals.get('pet_id') and not vals.get('owner_id'):
                vals['owner_id'] = self.env['pet.pet'].browse(vals['pet_id']).owner_id.id
        return vals_list

    def action_issue(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError(_('Add at least one medicine line before issuing the prescription.'))
            rec.state = 'issued'

    def action_cancel(self):
        self.write({'state': 'cancelled'})


class PetPrescriptionLine(models.Model):
    _name = 'pet.prescription.line'
    _description = 'Pet Prescription Medicine Line'
    _order = 'id'
    _check_company_auto = True

    prescription_id = fields.Many2one(
        comodel_name='pet.prescription',
        string='Prescription',
        required=True,
        ondelete='cascade',
        index=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        related='prescription_id.company_id',
        store=True,
        related_sudo=False,
    )
    owner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Owner',
        related='prescription_id.owner_id',
        store=True,
        related_sudo=False,
    )
    # Safe optional product reference (Member 4 owns inventory; no stock mutations here).
    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Catalog Product (Optional)',
        ondelete='set null',
    )
    medicine_name = fields.Char(string='Medicine Name', required=True)
    dosage = fields.Char(string='Dosage', required=True, help='e.g. 5 ml, 1 tablet')
    frequency = fields.Char(string='Frequency', required=True, help='e.g. Twice daily')
    duration = fields.Char(string='Duration', required=True, help='e.g. 7 days')
    route = fields.Selection(
        selection=[
            ('oral', 'Oral'),
            ('topical', 'Topical'),
            ('injectable', 'Injectable'),
            ('ophthalmic', 'Ophthalmic'),
            ('otic', 'Otic'),
            ('other', 'Other'),
        ],
        string='Route',
        default='oral',
        required=True,
    )
    instructions = fields.Char(string='Instructions')

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id and not self.medicine_name:
            self.medicine_name = self.product_id.display_name
