from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request
from odoo.http.stream import content_disposition

from odoo.addons.portal.controllers.portal import CustomerPortal


class PashumitraMedicalPortal(CustomerPortal):

    def _check_pet_access(self, pet_id):
        try:
            pet_sudo = self._document_check_access('pet.pet', pet_id)
        except (AccessError, MissingError):
            return None
        if not request.env.user._is_internal() and pet_sudo.owner_id != request.env.user.partner_id:
            return None
        return pet_sudo

    @http.route(['/my/pets/<int:pet_id>/health-card'], type='http', auth='user', website=True)
    def portal_pet_health_card(self, pet_id, **kw):
        pet_sudo = self._check_pet_access(pet_id)
        if not pet_sudo:
            return request.redirect('/my/pets')
        vaccinations = request.env['pet.vaccination'].search([
            ('pet_id', '=', pet_sudo.id),
            ('owner_id', '=', pet_sudo.owner_id.id),
            ('state', '!=', 'cancelled'),
        ], order='vaccination_date desc')
        weights = request.env['pet.weight.history'].search([
            ('pet_id', '=', pet_sudo.id),
            ('owner_id', '=', pet_sudo.owner_id.id),
        ], order='recorded_date desc', limit=5)
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'pet_health_card',
            'pet': pet_sudo,
            'vaccinations': vaccinations,
            'weights': weights,
            'species_label': dict(pet_sudo._fields['species'].selection).get(pet_sudo.species, pet_sudo.species),
        })
        return request.render('pashumitra_medical.portal_pet_health_card', values)

    @http.route(['/my/boarding/<int:boarding_id>/photo/<int:photo_id>'], type='http', auth='user', website=True)
    def portal_boarding_photo(self, boarding_id, photo_id, **kw):
        try:
            photo_sudo = self._document_check_access('pet.boarding.photo', photo_id)
        except (AccessError, MissingError):
            return request.make_response('Forbidden', status=403)
        if photo_sudo.boarding_id.id != boarding_id:
            return request.make_response('Forbidden', status=403)
        if not request.env.user._is_internal():
            if photo_sudo.owner_id != request.env.user.partner_id or not photo_sudo.is_portal_visible:
                return request.make_response('Forbidden', status=403)
        if not photo_sudo.image:
            return request.not_found()
        raw = photo_sudo.image.content
        filename = (photo_sudo.filename or photo_sudo.image.filename or f'boarding-{photo_sudo.id}.jpg').replace('\r', '').replace('\n', '')
        mimetype = photo_sudo.image.mimetype or 'image/jpeg'
        headers = [
            ('Content-Type', mimetype),
            ('Content-Length', str(len(raw))),
            ('Content-Disposition', content_disposition(filename, 'inline' if mimetype.startswith('image/') else 'attachment')),
            ('X-Content-Type-Options', 'nosniff'),
        ]
        return request.make_response(raw, headers=headers)
