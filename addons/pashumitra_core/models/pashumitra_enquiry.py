import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import single_email_re


class PashumitraEnquiry(models.Model):
    _name = 'pashumitra.enquiry'
    _description = 'Customer Enquiry'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'
    _rec_names_search = ('name', 'customer_name', 'email', 'phone', 'pet_name')
    _check_company_auto = True

    name = fields.Char(
        string='Enquiry Reference',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        index=True,
    )
    customer_name = fields.Char(
        string='Customer Name',
        required=True,
        tracking=True,
        index=True,
    )
    email = fields.Char(
        string='Email',
        tracking=True,
    )
    phone = fields.Char(
        string='Phone',
        tracking=True,
    )
    address = fields.Char(
        string='Address',
    )
    enquiry_type = fields.Selection(
        selection=[
            ('general', 'General Enquiry'),
            ('consultation', 'Veterinary Consultation'),
            ('grooming', 'Grooming'),
            ('vaccination', 'Vaccination'),
            ('boarding', 'Boarding'),
            ('emergency', 'Emergency'),
            ('other', 'Other'),
        ],
        string='Enquiry Type',
        default='general',
        required=True,
        tracking=True,
    )
    existing_partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Existing Owner',
        domain="[('company_id', 'in', [company_id, False]), ('active', '=', True)]",
        help='Optional: select an existing owner to link directly during conversion.',
    )
    source = fields.Selection(
        selection=[
            ('walk_in', 'Walk-in'),
            ('phone', 'Phone'),
            ('website', 'Website'),
            ('referral', 'Referral'),
            ('social', 'Social Media'),
            ('other', 'Other'),
        ],
        string='Enquiry Source',
        default='walk_in',
        required=True,
        tracking=True,
    )
    pet_name = fields.Char(
        string='Pet Name',
        tracking=True,
    )
    pet_species = fields.Selection(
        selection=lambda self: self.env['pet.pet']._fields['species'].selection,
        string='Species',
    )
    pet_breed = fields.Char(
        string='Breed',
    )
    pet_gender = fields.Selection(
        selection=lambda self: self.env['pet.pet']._fields['gender'].selection,
        string='Gender',
        default='unknown',
    )
    pet_date_of_birth = fields.Date(
        string='Pet Date of Birth',
    )
    pet_microchip_number = fields.Char(
        string='Microchip Number',
    )
    state = fields.Selection(
        selection=[
            ('new', 'New'),
            ('contacted', 'In Progress'),
            ('converted', 'Converted'),
            ('lost', 'Cancelled'),
        ],
        string='Status',
        default='new',
        required=True,
        tracking=True,
        copy=False,
    )
    assigned_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Assigned To',
        default=lambda self: self.env.user,
        domain="[('share', '=', False)]",
        tracking=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    notes = fields.Text(
        string='Notes',
    )
    lead_id = fields.Many2one(
        comodel_name='crm.lead',
        string='CRM Lead',
        readonly=True,
        copy=False,
        ondelete='set null',
        index='btree_not_null',
        tracking=True,
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Converted Owner',
        readonly=True,
        copy=False,
        ondelete='set null',
        index='btree_not_null',
    )
    pet_id = fields.Many2one(
        comodel_name='pet.pet',
        string='Converted Pet',
        readonly=True,
        copy=False,
        ondelete='set null',
        index='btree_not_null',
    )
    is_converted = fields.Boolean(
        string='Converted',
        compute='_compute_is_converted',
        store=True,
    )
    conversion_date = fields.Datetime(
        string='Converted On',
        readonly=True,
        copy=False,
    )

    _unique_lead_id = models.UniqueIndex(
        '(lead_id) WHERE lead_id IS NOT NULL',
        'This CRM lead is already linked to another PashuMitra enquiry.',
    )

    @api.depends('state', 'partner_id')
    def _compute_is_converted(self):
        for enquiry in self:
            enquiry.is_converted = enquiry.state == 'converted' or bool(enquiry.partner_id)

    @staticmethod
    def _normalize_email(value):
        if not value:
            return False
        normalized = value.strip().lower()
        return normalized or False

    @staticmethod
    def _normalize_phone_digits(value):
        if not value:
            return ''
        return re.sub(r'\D+', '', value)

    @api.constrains('email')
    def _check_email_format(self):
        for enquiry in self:
            if enquiry.email and not single_email_re.match(enquiry.email.strip()):
                raise ValidationError(_('Please enter a valid email address: %s', enquiry.email))

    @api.constrains('pet_date_of_birth')
    def _check_pet_date_of_birth(self):
        today = fields.Date.context_today(self)
        for enquiry in self:
            if enquiry.pet_date_of_birth and enquiry.pet_date_of_birth > today:
                raise ValidationError(_('Pet date of birth cannot be in the future.'))

    @api.constrains('pet_name', 'pet_species')
    def _check_pet_details_pair(self):
        for enquiry in self:
            if bool(enquiry.pet_name) != bool(enquiry.pet_species):
                raise ValidationError(_(
                    'Please provide both Pet Name and Species, or leave both empty if pet details are not yet known.'
                ))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('pashumitra.enquiry') or _('New')
            if 'email' in vals:
                vals['email'] = self._normalize_email(vals['email'])
            if vals.get('phone'):
                vals['phone'] = vals['phone'].strip()
        return vals_list

    def write(self, vals):
        if 'email' in vals:
            vals = dict(vals, email=self._normalize_email(vals['email']))
        if vals.get('phone'):
            vals = dict(vals, phone=vals['phone'].strip())
        return super().write(vals)

    # ------------------------------------------------------------------
    # Workflow actions
    # ------------------------------------------------------------------

    def action_mark_contacted(self):
        for enquiry in self:
            if enquiry.state != 'new':
                raise UserError(_('Only new enquiries can be moved to In Progress.'))
            enquiry.state = 'contacted'

    def action_mark_lost(self):
        for enquiry in self:
            if enquiry.is_converted:
                raise UserError(_('A converted enquiry cannot be cancelled.'))
            enquiry.state = 'lost'

    def action_reset_to_new(self):
        for enquiry in self:
            if enquiry.is_converted:
                raise UserError(_('A converted enquiry cannot be reset to New.'))
            enquiry.state = 'new'

    # ------------------------------------------------------------------
    # Owner / Pet deduplication helpers
    # ------------------------------------------------------------------

    def _find_existing_owner(self):
        """Find an existing partner matching normalized email or phone within company."""
        self.ensure_one()
        Partner = self.env['res.partner']
        company_domain = [('company_id', 'in', [self.company_id.id, False]), ('active', '=', True)]

        email_match = Partner
        if self.email:
            norm_email = self._normalize_email(self.email)
            email_match = Partner.search(company_domain + [('email', '=ilike', norm_email)], limit=1)

        phone_match = Partner
        norm_digits = self._normalize_phone_digits(self.phone)
        if len(norm_digits) >= 7:
            tail = norm_digits[-10:] if len(norm_digits) >= 10 else norm_digits
            # Narrow candidates in SQL via last 4 digits, then compare exact normalized digits.
            candidates = Partner.search(company_domain + [('phone', 'ilike', tail[-4:])])
            for candidate in candidates:
                cand_digits = self._normalize_phone_digits(candidate.phone)
                if not cand_digits:
                    continue
                if cand_digits == norm_digits or (len(cand_digits) >= 10 and len(norm_digits) >= 10 and cand_digits[-10:] == norm_digits[-10:]):
                    phone_match = candidate
                    break

        if email_match and phone_match and email_match != phone_match:
            raise UserError(_(
                'Duplicate owner conflict: email matches "%(email_partner)s" while phone matches "%(phone_partner)s". '
                'Please resolve the contact details before converting.',
                email_partner=email_match.display_name,
                phone_partner=phone_match.display_name,
            ))

        return email_match or phone_match

    def _find_existing_pet(self, owner):
        """Find an existing pet for the same owner by name+species or microchip."""
        self.ensure_one()
        Pet = self.env['pet.pet']
        if self.pet_microchip_number:
            norm_chip = Pet._normalize_microchip(self.pet_microchip_number)
            if norm_chip:
                chip_pet = Pet.search([
                    ('microchip_number', '=', norm_chip),
                    ('company_id', '=', self.company_id.id),
                ], limit=1)
                if chip_pet:
                    if chip_pet.owner_id != owner:
                        raise UserError(_(
                            'Microchip %(chip)s is already registered to a different owner (%(owner)s).',
                            chip=norm_chip,
                            owner=chip_pet.owner_id.display_name,
                        ))
                    return chip_pet

        return Pet.search([
            ('owner_id', '=', owner.id),
            ('company_id', '=', self.company_id.id),
            ('name', '=ilike', self.pet_name.strip()),
            ('species', '=', self.pet_species),
        ], limit=1)

    # ------------------------------------------------------------------
    # Conversion & CRM integration
    # ------------------------------------------------------------------

    def action_convert_to_owner_pet(self):
        """Transactionally convert enquiry into res.partner and optional pet.pet."""
        self.ensure_one()
        if self.state == 'lost':
            raise UserError(_('Reset the enquiry to New before converting it.'))

        # Lock enquiry row to prevent concurrent double conversion.
        self.env.cr.execute('SELECT id FROM pashumitra_enquiry WHERE id = %s FOR UPDATE', (self.id,))
        self.invalidate_recordset(['state', 'is_converted', 'partner_id', 'pet_id'])
        if self.is_converted:
            raise UserError(_('This enquiry has already been converted.'))

        if bool(self.pet_name) != bool(self.pet_species):
            raise ValidationError(_(
                'Please provide both Pet Name and Species, or leave both empty to convert the owner only.'
            ))

        with self.env.cr.savepoint():
            if self.existing_partner_id:
                if self.existing_partner_id.company_id and self.existing_partner_id.company_id != self.company_id:
                    raise UserError(_('Selected existing owner belongs to a different company.'))
                owner = self.existing_partner_id
                owner_created = False
            else:
                owner = self._find_existing_owner()
                owner_created = False
            if not owner:
                owner = self.env['res.partner'].create({
                    'name': self.customer_name.strip(),
                    'email': self.email or False,
                    'phone': self.phone or False,
                    'street': self.address or False,
                    'is_pet_owner': True,
                    'is_company': False,
                    'company_id': self.company_id.id,
                })
                owner_created = True
            elif not owner.is_pet_owner:
                owner.is_pet_owner = True

            pet = self.env['pet.pet']
            pet_created = False
            if self.pet_name and self.pet_species:
                pet = self._find_existing_pet(owner)
                if not pet:
                    pet_vals = {
                        'name': self.pet_name.strip(),
                        'owner_id': owner.id,
                        'company_id': self.company_id.id,
                        'species': self.pet_species,
                        'breed': self.pet_breed or False,
                        'gender': self.pet_gender or 'unknown',
                        'date_of_birth': self.pet_date_of_birth or False,
                        'microchip_number': self.pet_microchip_number or False,
                    }
                    pet = self.env['pet.pet'].create(pet_vals)
                    pet_created = True

            self.write({
                'partner_id': owner.id,
                'pet_id': pet.id if pet else False,
                'state': 'converted',
                'conversion_date': fields.Datetime.now(),
            })

            if self.lead_id:
                lead_vals = {}
                if not self.lead_id.partner_id:
                    lead_vals['partner_id'] = owner.id
                if lead_vals:
                    self.lead_id.write(lead_vals)
                if self.lead_id.won_status == 'pending' and self.lead_id.type == 'opportunity':
                    self.lead_id.action_set_won()

            owner_msg = _('Created new owner %s.', owner.display_name) if owner_created else _('Linked existing owner %s.', owner.display_name)
            if pet:
                pet_msg = _('Created new pet %s.', pet.display_name) if pet_created else _('Linked existing pet %s.', pet.display_name)
            else:
                pet_msg = _('No pet created (pet details not provided).')
            self.message_post(body=f'{owner_msg} {pet_msg}')

        return {
            'type': 'ir.actions.act_window',
            'name': _('Converted Pet') if pet else _('Converted Owner'),
            'res_model': 'pet.pet' if pet else 'res.partner',
            'res_id': pet.id if pet else owner.id,
            'view_mode': 'form',
        }

    def action_create_crm_lead(self):
        """Create and link a CRM lead/opportunity without duplicating existing leads."""
        self.ensure_one()
        if self.lead_id:
            raise UserError(_(
                'A CRM lead is already linked to this enquiry: %s',
                self.lead_id.display_name,
            ))

        lead_name = _('[%(ref)s] %(customer)s', ref=self.name, customer=self.customer_name)
        if self.pet_name:
            lead_name = f'{lead_name} - {self.pet_name}'

        description_parts = [f'PashuMitra Enquiry: {self.name}']
        if self.pet_name:
            description_parts.append(f'Pet: {self.pet_name} ({self.pet_species or ""})')
        if self.notes:
            description_parts.append(self.notes)

        lead = self.env['crm.lead'].create({
            'name': lead_name,
            'type': 'opportunity',
            'partner_id': self.partner_id.id or False,
            'contact_name': self.customer_name,
            'email_from': self.email or False,
            'phone': self.phone or False,
            'user_id': self.assigned_user_id.id or self.env.user.id,
            'company_id': self.company_id.id,
            'description': '<br/>'.join(description_parts),
        })
        self.lead_id = lead.id
        self.message_post(body=_('Linked to CRM lead: %s', lead.display_name))
        return self.action_view_crm_lead()

    # ------------------------------------------------------------------
    # Smart button actions
    # ------------------------------------------------------------------

    def action_view_crm_lead(self):
        self.ensure_one()
        if not self.lead_id:
            raise UserError(_('No CRM lead is linked to this enquiry.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('CRM Lead'),
            'res_model': 'crm.lead',
            'res_id': self.lead_id.id,
            'view_mode': 'form',
        }

    def action_view_owner(self):
        self.ensure_one()
        if not self.partner_id:
            raise UserError(_('This enquiry has not been converted to an owner yet.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pet Owner'),
            'res_model': 'res.partner',
            'res_id': self.partner_id.id,
            'view_mode': 'form',
        }

    def action_view_pet(self):
        self.ensure_one()
        if not self.pet_id:
            raise UserError(_('No pet is linked to this enquiry.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pet'),
            'res_model': 'pet.pet',
            'res_id': self.pet_id.id,
            'view_mode': 'form',
        }
