from odoo import http
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal


class PashumitraFinancePortal(CustomerPortal):

    @http.route(['/my/wellness'], type='http', auth='user', website=True)
    def portal_my_wellness(self, **kw):
        partner = request.env.user.partner_id
        subscriptions = request.env['pashumitra.wellness.subscription'].search([
            ('owner_id', '=', partner.id),
        ], order='start_date desc, id desc')
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'my_wellness',
            'subscriptions': subscriptions,
        })
        return request.render('pashumitra_finance.portal_my_wellness', values)
