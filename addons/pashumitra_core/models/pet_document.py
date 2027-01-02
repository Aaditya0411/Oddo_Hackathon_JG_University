from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PetDocument(models.Model):
    _name = 'pet.document'
    _description = 'Pet Document'
    _order = 'upload_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(
        string='Document Name',
        required=True,
        index=True,
    )
    document_type = fields.Selection(
        selection=[
            ('vaccination', 'Vaccination Certificate'),
            ('medical', 'Medical Report'),
            ('prescription', 'Prescription'),
            ('lab', 'Lab Report'),
            ('insurance', 'Insurance Document'),
            ('other', 'Other'),
        ],
        string='Document Type',
        default='other',
        required=True,
    )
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
        index=True,
        related_sudo=False,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        related='pet_id.company_id',
        store=True,
        index=True,
        related_sudo=False,
    )
    file = fields.Binary(
        string='Attachment',
        attachment=True,
        required=True,
    )
    filename = fields.Char(
        string='File Name',
    )
    upload_date = fields.Date(
        string='Upload Date',
        default=fields.Date.context_today,
        required=True,
        readonly=True,
    )
    expiry_date = fields.Date(
        string='Expiry Date',
    )
    expiry_status = fields.Selection(
        selection=[
            ('no_expiry', 'No Expiry'),
            ('valid', 'Valid'),
            ('expiring_soon', 'Expiring Soon'),
            ('expired', 'Expired'),
        ],
        string='Expiry Status',
        compute='_compute_expiry_status',
        search='_search_expiry_status',
    )
    description = fields.Text(
        string='Description',
    )
    uploaded_by_id = fields.Many2one(
        comodel_name='res.users',
        string='Uploaded By',
        default=lambda self: self.env.user,
        readonly=True,
    )
    is_portal_visible = fields.Boolean(
        string='Visible on Customer Portal',
        default=False,
        help='Explicitly opt in before sharing this document with the pet owner on the portal.',
    )

    @api.depends('expiry_date')
    def _compute_expiry_status(self):
        today = fields.Date.context_today(self)
        soon_threshold = today + timedelta(days=30)
        for doc in self:
            if not doc.expiry_date:
                doc.expiry_status = 'no_expiry'
            elif doc.expiry_date < today:
                doc.expiry_status = 'expired'
            elif doc.expiry_date <= soon_threshold:
                doc.expiry_status = 'expiring_soon'
            else:
                doc.expiry_status = 'valid'

    def _search_expiry_status(self, operator, value):
        if operator not in ('=', '!='):
            return NotImplemented
        today = fields.Date.context_today(self)
        soon_threshold = today + timedelta(days=30)
        mapping = {
            'no_expiry': [('expiry_date', '=', False)],
            'expired': [('expiry_date', '<', today)],
            'expiring_soon': [('expiry_date', '>=', today), ('expiry_date', '<=', soon_threshold)],
            'valid': [('expiry_date', '>', soon_threshold)],
        }
        domain = mapping.get(value)
        if not domain:
            return [('id', '=', False)] if operator == '=' else []
        if operator == '!=':
            return ['!'] + domain
        return domain

    @api.constrains('expiry_date', 'upload_date')
    def _check_expiry_date(self):
        for doc in self:
            if doc.expiry_date and doc.upload_date and doc.expiry_date < doc.upload_date:
                raise ValidationError(_('Expiry date cannot be earlier than the upload date.'))

    def action_download_document(self):
        """Return a secure backend download URL for staff."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self._name}/{self.id}/file/{self.filename or self.name}?download=true',
            'target': 'self',
        }
