import mimetypes
import re

from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request
from odoo.http.stream import content_disposition

from odoo.addons.portal.controllers.portal import CustomerPortal

SAFE_PREVIEW_MIMETYPES = frozenset({
    'application/pdf',
    'image/png',
    'image/jpeg',
    'image/gif',
    'image/webp',
})

PHONE_RE = re.compile(r'^[0-9+\-\s()]{7,20}$')


class PashumitraPortal(CustomerPortal):

    def _prepare_portal_counter_values(self, counter):
        partner = request.env.user.partner_id
        if counter == 'pet_count':
            return 'pet.pet', [('owner_id', '=', partner.id)], 'read'
        if counter == 'pet_document_count':
            return 'pet.document', [
                ('owner_id', '=', partner.id),
                ('is_portal_visible', '=', True),
            ], 'read'
        return super()._prepare_portal_counter_values(counter)

    def _get_portal_owner_partner(self):
        return request.env.user.partner_id

    def _check_pet_ownership(self, pet_id):
        """Verify current user owns the requested pet before accessing fields."""
        try:
            pet_sudo = self._document_check_access('pet.pet', pet_id)
        except (AccessError, MissingError):
            return None
        # Extra defense-in-depth for non-internal users
        partner = self._get_portal_owner_partner()
        if not request.env.user._is_internal() and pet_sudo.owner_id != partner:
            return None
        return pet_sudo

    def _check_document_ownership(self, doc_id):
        """Verify current user owns the document and it is explicitly portal-visible."""
        try:
            doc_sudo = self._document_check_access('pet.document', doc_id)
        except (AccessError, MissingError):
            return None
        partner = self._get_portal_owner_partner()
        if not request.env.user._is_internal():
            if doc_sudo.owner_id != partner or not doc_sudo.is_portal_visible:
                return None
        return doc_sudo

    @http.route(['/my/pashumitra'], type='http', auth='user', website=True)
    def portal_pashumitra_dashboard(self, **kw):
        partner = self._get_portal_owner_partner()
        pets = request.env['pet.pet'].search([('owner_id', '=', partner.id)], order='name, id')
        docs = request.env['pet.document'].search([
            ('owner_id', '=', partner.id),
            ('is_portal_visible', '=', True),
        ], order='upload_date desc, id desc', limit=5)
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'pashumitra_dashboard',
            'owner': partner,
            'pets': pets,
            'pet_count': len(pets),
            'recent_documents': docs,
            'document_count': request.env['pet.document'].search_count([
                ('owner_id', '=', partner.id),
                ('is_portal_visible', '=', True),
            ]),
        })
        return request.render('pashumitra_core.portal_pashumitra_dashboard', values)

    @http.route(['/my/pets'], type='http', auth='user', website=True)
    def portal_my_pets(self, **kw):
        partner = self._get_portal_owner_partner()
        pets = request.env['pet.pet'].search([('owner_id', '=', partner.id)], order='name, id')
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'my_pets',
            'pets': pets,
            'owner': partner,
        })
        return request.render('pashumitra_core.portal_my_pets', values)

    @http.route(['/my/pets/<int:pet_id>'], type='http', auth='user', website=True)
    def portal_pet_detail(self, pet_id, **kw):
        pet_sudo = self._check_pet_ownership(pet_id)
        if not pet_sudo:
            return request.redirect('/my/pets')

        documents = request.env['pet.document'].search([
            ('pet_id', '=', pet_sudo.id),
            ('is_portal_visible', '=', True),
        ], order='upload_date desc, id desc')

        species_label = dict(pet_sudo._fields['species'].selection).get(pet_sudo.species, pet_sudo.species)
        gender_label = dict(pet_sudo._fields['gender'].selection).get(pet_sudo.gender, pet_sudo.gender)
        temperament_label = dict(pet_sudo._fields['temperament'].selection).get(pet_sudo.temperament, pet_sudo.temperament)

        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'pet_detail',
            'pet': pet_sudo,
            'species_label': species_label,
            'gender_label': gender_label,
            'temperament_label': temperament_label,
            'documents': documents,
            'extra_sections': pet_sudo._get_portal_pet_sections(),
        })
        return request.render('pashumitra_core.portal_pet_detail', values)

    @http.route(['/my/documents'], type='http', auth='user', website=True)
    def portal_my_documents(self, **kw):
        partner = self._get_portal_owner_partner()
        documents = request.env['pet.document'].search([
            ('owner_id', '=', partner.id),
            ('is_portal_visible', '=', True),
        ], order='upload_date desc, id desc')
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'my_documents',
            'documents': documents,
            'owner': partner,
        })
        return request.render('pashumitra_core.portal_my_documents', values)

    def _serve_portal_document(self, doc_id, inline=False):
        doc_sudo = self._check_document_ownership(doc_id)
        if not doc_sudo:
            return request.make_response('Forbidden', status=403)
        if not doc_sudo.file:
            return request.not_found()

        raw_bytes = doc_sudo.file.content
        filename = (doc_sudo.filename or doc_sudo.file.filename or doc_sudo.name or f'document-{doc_sudo.id}').replace('\r', '').replace('\n', '')
        mimetype = mimetypes.guess_type(filename)[0] or doc_sudo.file.mimetype or 'application/octet-stream'

        # Only serve inline for safe non-scriptable MIME types to prevent stored XSS.
        disposition_type = 'inline' if (inline and mimetype in SAFE_PREVIEW_MIMETYPES) else 'attachment'
        headers = [
            ('Content-Type', mimetype),
            ('Content-Length', str(len(raw_bytes))),
            ('Content-Disposition', content_disposition(filename, disposition_type)),
            ('X-Content-Type-Options', 'nosniff'),
        ]
        return request.make_response(raw_bytes, headers=headers)

    @http.route(['/my/documents/<int:doc_id>/download'], type='http', auth='user', website=True)
    def portal_document_download(self, doc_id, **kw):
        return self._serve_portal_document(doc_id, inline=False)

    @http.route(['/my/documents/<int:doc_id>/preview'], type='http', auth='user', website=True)
    def portal_document_preview(self, doc_id, **kw):
        return self._serve_portal_document(doc_id, inline=True)

    @staticmethod
    def _validate_owner_profile_post(post):
        """Validate and return allowlisted owner contact updates + error dict."""
        errors = {}
        cleaned = {}

        for field_name, label, max_len in [
            ('emergency_contact_name', 'Emergency contact name', 120),
            ('street', 'Address line 1', 120),
            ('street2', 'Address line 2', 120),
            ('city', 'City', 80),
            ('zip', 'ZIP / Postal code', 20),
        ]:
            val = (post.get(field_name) or '').strip()
            if len(val) > max_len:
                errors[field_name] = f'{label} must be {max_len} characters or fewer.'
            else:
                cleaned[field_name] = val or False

        for phone_field, label in [
            ('phone', 'Phone number'),
            ('emergency_contact_phone', 'Emergency contact phone'),
        ]:
            val = (post.get(phone_field) or '').strip()
            if val:
                digits = re.sub(r'\D+', '', val)
                if not PHONE_RE.match(val) or len(digits) < 7 or len(digits) > 15:
                    errors[phone_field] = f'Please enter a valid {label.lower()} (7–15 digits).'
                else:
                    cleaned[phone_field] = val
            else:
                cleaned[phone_field] = False

        return cleaned, errors

    @http.route(['/my/pashumitra/profile'], type='http', auth='user', website=True, methods=['GET', 'POST'])
    def portal_owner_profile(self, **post):
        # Always bind strictly to the logged-in user's own partner record (ignore any submitted partner_id).
        partner = self._get_portal_owner_partner()
        errors = {}
        success_message = None
        form_values = {
            'phone': partner.phone or '',
            'street': partner.street or '',
            'street2': partner.street2 or '',
            'city': partner.city or '',
            'zip': partner.zip or '',
            'emergency_contact_name': partner.emergency_contact_name or '',
            'emergency_contact_phone': partner.emergency_contact_phone or '',
        }

        if request.httprequest.method == 'POST':
            cleaned, errors = self._validate_owner_profile_post(post)
            # Keep user's submitted values visible on validation failure.
            for key in form_values:
                if key in post:
                    form_values[key] = (post.get(key) or '').strip()
            if not errors:
                # Narrow sudo strictly on the authenticated user's own partner and allowlisted fields,
                # because base.group_portal has read-only access to res.partner in Odoo.
                partner.sudo().write(cleaned)
                success_message = 'Your profile and emergency contact details have been updated.'
                form_values = {
                    'phone': partner.phone or '',
                    'street': partner.street or '',
                    'street2': partner.street2 or '',
                    'city': partner.city or '',
                    'zip': partner.zip or '',
                    'emergency_contact_name': partner.emergency_contact_name or '',
                    'emergency_contact_phone': partner.emergency_contact_phone or '',
                }

        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'pashumitra_profile',
            'owner': partner,
            'pet_count': request.env['pet.pet'].search_count([('owner_id', '=', partner.id)]),
            'form_values': form_values,
            'errors': errors,
            'success_message': success_message,
        })
        return request.render('pashumitra_core.portal_owner_profile', values)
