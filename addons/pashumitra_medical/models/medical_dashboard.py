from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class PashumitraDashboardMedicalExtend(models.AbstractModel):
    _inherit = 'pashumitra.dashboard'

    @api.model
    def _get_integration_cards(self):
        cards = super()._get_integration_cards()
        today = fields.Date.context_today(self)
        company_ids = self.env.companies.ids
        if self.env['pet.boarding'].has_access('read'):
            active_boardings = self.env['pet.boarding'].search_count([
                ('company_id', 'in', company_ids),
                ('state', '=', 'checked_in'),
            ])
            cards.append({
                'key': 'active_boardings',
                'label': _('Active Boardings'),
                'value': active_boardings,
                'action_model': 'pet.boarding',
                'action_domain': [('state', '=', 'checked_in')],
            })
        if self.env['pet.vaccination'].has_access('read'):
            overdue_vax = self.env['pet.vaccination'].search_count([
                ('company_id', 'in', company_ids),
                ('state', '!=', 'cancelled'),
                ('next_due_date', '<', today),
            ])
            cards.append({
                'key': 'overdue_vaccines',
                'label': _('Overdue Vaccines'),
                'value': overdue_vax,
                'action_model': 'pet.vaccination',
                'action_domain': [('due_status', '=', 'overdue')],
            })
        return cards


class PashumitraMedicalDashboard(models.AbstractModel):
    _name = 'pashumitra.medical.dashboard'
    _description = 'Medical & Boarding OWL 3 Dashboard Provider'

    @api.model
    def get_dashboard_data(self):
        user = self.env.user
        if not user.has_group('pashumitra_core.group_pashumitra_staff'):
            raise AccessError(_('Only PashuMitra staff can access the Medical & Boarding dashboard.'))

        company_ids = self.env.companies.ids
        dom = [('company_id', 'in', company_ids)]
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=30)

        med_count = self.env['pet.medical.record'].search_count(dom) if self.env['pet.medical.record'].has_access('read') else 0
        rx_count = self.env['pet.prescription'].search_count(dom + [('state', '=', 'issued')]) if self.env['pet.prescription'].has_access('read') else 0
        overdue_vax = self.env['pet.vaccination'].search_count(dom + [('state', '!=', 'cancelled'), ('next_due_date', '<', today)])
        due_soon_vax = self.env['pet.vaccination'].search_count(dom + [('state', '!=', 'cancelled'), ('next_due_date', '>=', today), ('next_due_date', '<=', soon)])
        active_boardings = self.env['pet.boarding'].search_count(dom + [('state', '=', 'checked_in')]) if self.env['pet.boarding'].has_access('read') else 0
        total_kennels = self.env['pet.kennel'].search_count(dom + [('active', '=', True)])
        pending_feed = self.env['pet.boarding.feeding'].search_count(dom + [('is_done', '=', False), ('feed_date', '=', today)]) if self.env['pet.boarding.feeding'].has_access('read') else 0
        pending_meds = self.env['pet.boarding.medication'].search_count(dom + [('is_given', '=', False), ('med_date', '=', today)]) if self.env['pet.boarding.medication'].has_access('read') else 0

        due_list = []
        for v in self.env['pet.vaccination'].search(
            dom + [('state', '!=', 'cancelled'), ('next_due_date', '!=', False), ('next_due_date', '<=', soon)],
            order='next_due_date asc', limit=6,
        ):
            due_list.append({
                'id': v.id,
                'name': v.name,
                'pet_name': v.pet_id.name,
                'vaccine_name': v.vaccine_name,
                'next_due_date': v.next_due_date.isoformat(),
                'due_status': v.due_status,
            })

        return {
            'user_name': user.name,
            'kpis': {
                'medical_records': med_count,
                'issued_rx': rx_count,
                'overdue_vax': overdue_vax,
                'due_soon_vax': due_soon_vax,
                'active_boardings': active_boardings,
                'available_kennels': max(total_kennels - active_boardings, 0),
                'pending_feed': pending_feed,
                'pending_meds': pending_meds,
            },
            'due_vaccinations': due_list,
        }
