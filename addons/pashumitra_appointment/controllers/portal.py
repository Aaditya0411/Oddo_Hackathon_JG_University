from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal


class PashumitraAppointmentPortal(CustomerPortal):

    def _prepare_portal_counter_values(self, counter):
        if counter == 'appointment_count':
            return 'pashumitra.appointment', [
                ('owner_id', '=', request.env.user.partner_id.id),
            ], 'read'
        return super()._prepare_portal_counter_values(counter)

    def _check_appointment_ownership(self, appointment_id):
        try:
            apt_sudo = self._document_check_access('pashumitra.appointment', appointment_id)
        except (AccessError, MissingError):
            return None
        if not request.env.user._is_internal() and apt_sudo.owner_id != request.env.user.partner_id:
            return None
        return apt_sudo

    @http.route(['/my/appointments'], type='http', auth='user', website=True)
    def portal_my_appointments(self, **kw):
        partner = request.env.user.partner_id
        appointments = request.env['pashumitra.appointment'].search([
            ('owner_id', '=', partner.id),
        ], order='scheduled_start desc, id desc')
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'my_appointments',
            'appointments': appointments,
        })
        return request.render('pashumitra_appointment.portal_my_appointments', values)

    @http.route(['/my/appointments/<int:appointment_id>'], type='http', auth='user', website=True)
    def portal_appointment_detail(self, appointment_id, **kw):
        apt_sudo = self._check_appointment_ownership(appointment_id)
        if not apt_sudo:
            return request.redirect('/my/appointments')
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'appointment_detail',
            'appointment': apt_sudo,
            'local_start': apt_sudo._format_local_start(),
            'type_label': dict(apt_sudo._fields['appointment_type'].selection).get(apt_sudo.appointment_type, apt_sudo.appointment_type),
            'state_label': dict(apt_sudo._fields['state'].selection).get(apt_sudo.state, apt_sudo.state),
        })
        return request.render('pashumitra_appointment.portal_appointment_detail', values)
