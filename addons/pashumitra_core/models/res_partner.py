import re

from odoo import _, api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_pet_owner = fields.Boolean(
        string='Is Pet Owner',
        default=False,
        help='Indicates that this contact is a registered pet owner at PashuMitra.',
    )
    owner_registration_date = fields.Date(
        string='Registration Date',
        default=fields.Date.context_today,
        help='Date when this pet owner was registered with the clinic.',
    )
    emergency_contact_name = fields.Char(
        string='Emergency Contact Name',
        help='Backup person to contact during veterinary emergencies.',
    )
    emergency_contact_phone = fields.Char(
        string='Emergency Contact Phone',
        help='Phone number for the emergency contact.',
    )
    pet_ids = fields.One2many(
        comodel_name='pet.pet',
        inverse_name='owner_id',
        string='Pets',
    )
    pet_count = fields.Integer(
        string='Pet Count',
        compute='_compute_pet_count',
    )
    clinic_notes = fields.Text(
        string='Internal Clinic Notes',
        groups='pashumitra_core.group_pashumitra_staff',
        help='Internal staff notes about this pet owner. Never visible on the customer portal.',
    )
    duplicate_owner_warning = fields.Char(
        string='Potential Duplicate Owner',
        compute='_compute_duplicate_owner_warning',
        groups='pashumitra_core.group_pashumitra_staff',
    )

    @staticmethod
    def _pashumitra_norm_email(value):
        return value.strip().lower() if value and value.strip() else False

    @staticmethod
    def _pashumitra_norm_phone_digits(value):
        return re.sub(r'\D+', '', value) if value else ''

    @api.depends('pet_ids')
    def _compute_pet_count(self):
        pet_counts = dict(
            self.env['pet.pet']._read_group(
                domain=[('owner_id', 'in', self.ids)],
                groupby=['owner_id'],
                aggregates=['__count'],
            )
        )
        for partner in self:
            partner.pet_count = pet_counts.get(partner, 0)

    @api.depends('is_pet_owner', 'email', 'phone', 'company_id')
    def _compute_duplicate_owner_warning(self):
        for partner in self:
            partner.duplicate_owner_warning = False
            if not partner.is_pet_owner or not (partner.email or partner.phone):
                continue
            domain = [
                ('active', '=', True),
                ('is_pet_owner', '=', True),
                ('company_id', 'in', [partner.company_id.id or self.env.company.id, False]),
            ]
            if partner._origin.id:
                domain.append(('id', '!=', partner._origin.id))
            matches = self.browse()
            norm_email = self._pashumitra_norm_email(partner.email)
            if norm_email:
                matches |= self.search(domain + [('email', '=ilike', norm_email)], limit=3)
            norm_digits = self._pashumitra_norm_phone_digits(partner.phone)
            if len(norm_digits) >= 7:
                tail = norm_digits[-10:] if len(norm_digits) >= 10 else norm_digits
                candidates = self.search(domain + [('phone', 'ilike', tail[-4:])], limit=10)
                for cand in candidates:
                    cd = self._pashumitra_norm_phone_digits(cand.phone)
                    if cd == norm_digits or (len(cd) >= 10 and len(norm_digits) >= 10 and cd[-10:] == norm_digits[-10:]):
                        matches |= cand
            if matches:
                names = ', '.join(matches[:3].mapped('display_name'))
                partner.duplicate_owner_warning = _(
                    'Possible duplicate pet owner(s) with matching email or phone: %s',
                    names,
                )

    def action_view_pets(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pets'),
            'res_model': 'pet.pet',
            'view_mode': 'list,kanban,form',
            'domain': [('owner_id', '=', self.id)],
            'context': {
                'default_owner_id': self.id,
            },
        }
