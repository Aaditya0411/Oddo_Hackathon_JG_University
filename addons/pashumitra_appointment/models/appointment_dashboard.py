from datetime import datetime, time
from zoneinfo import ZoneInfo

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class PashumitraDashboardExtend(models.AbstractModel):
    _inherit = 'pashumitra.dashboard'

    @api.model
    def _get_integration_cards(self):
        cards = super()._get_integration_cards()
        if not self.env['pashumitra.appointment'].has_access('read'):
            return cards
        company_ids = self.env.companies.ids
        tz = ZoneInfo(self.env.user.tz or self.env.company.partner_id.tz or 'Asia/Kolkata')
        today_local = datetime.now(tz).date()
        start_utc = datetime.combine(today_local, time.min, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
        end_utc = datetime.combine(today_local, time.max, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
        Appointment = self.env['pashumitra.appointment']
        today_count = Appointment.search_count([
            ('company_id', 'in', company_ids),
            ('scheduled_start', '>=', start_utc),
            ('scheduled_start', '<=', end_utc),
            ('state', '!=', 'cancelled'),
        ])
        emergency_count = Appointment.search_count([
            ('company_id', 'in', company_ids),
            ('is_emergency', '=', True),
            ('state', 'in', ('draft', 'confirmed', 'checked_in', 'in_progress')),
        ])
        cards.extend([
            {
                'key': 'appointments_today',
                'label': _("Today's Appointments"),
                'value': today_count,
                'action_model': 'pashumitra.appointment',
                'action_domain': [('scheduled_start', '>=', start_utc), ('scheduled_start', '<=', end_utc)],
            },
            {
                'key': 'emergency_active',
                'label': _('Active Emergencies'),
                'value': emergency_count,
                'action_model': 'pashumitra.appointment',
                'action_domain': [('is_emergency', '=', True), ('state', 'in', ('draft', 'confirmed', 'checked_in', 'in_progress'))],
            },
        ])
        return cards


class PashumitraAppointmentDashboard(models.AbstractModel):
    _name = 'pashumitra.appointment.dashboard'
    _description = 'Appointment & Grooming Dashboard Data Provider'

    @api.model
    def get_dashboard_data(self):
        user = self.env.user
        if not user.has_group('pashumitra_core.group_pashumitra_staff'):
            raise AccessError(_('Only PashuMitra staff can access the Appointment & Grooming dashboard.'))

        Appointment = self.env['pashumitra.appointment']
        company_ids = self.env.companies.ids
        base_domain = [('company_id', 'in', company_ids)]

        tz = ZoneInfo(user.tz or self.env.company.partner_id.tz or 'Asia/Kolkata')
        now_utc = fields.Datetime.now()
        today_local = datetime.now(tz).date()
        start_utc = datetime.combine(today_local, time.min, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)
        end_utc = datetime.combine(today_local, time.max, tzinfo=tz).astimezone(ZoneInfo('UTC')).replace(tzinfo=None)

        today_count = Appointment.search_count(base_domain + [
            ('scheduled_start', '>=', start_utc),
            ('scheduled_start', '<=', end_utc),
            ('state', '!=', 'cancelled'),
        ])
        upcoming_count = Appointment.search_count(base_domain + [
            ('scheduled_start', '>', now_utc),
            ('state', 'in', ('draft', 'confirmed')),
        ])
        completed_count = Appointment.search_count(base_domain + [('state', '=', 'completed')])
        cancelled_count = Appointment.search_count(base_domain + [('state', '=', 'cancelled')])
        emergency_count = Appointment.search_count(base_domain + [
            ('is_emergency', '=', True),
            ('state', 'in', ('draft', 'confirmed', 'checked_in', 'in_progress')),
        ])
        grooming_count = Appointment.search_count(base_domain + [
            ('appointment_type', '=', 'grooming'),
            ('state', '!=', 'cancelled'),
        ])

        workload_rows = Appointment._read_group(
            domain=base_domain + [
                ('staff_user_id', '!=', False),
                ('state', 'in', ('confirmed', 'checked_in', 'in_progress')),
            ],
            groupby=['staff_user_id'],
            aggregates=['__count'],
        )
        staff_workload = sorted(
            [
                {'user_id': u.id, 'name': u.name, 'count': cnt}
                for u, cnt in workload_rows
            ],
            key=lambda r: r['count'],
            reverse=True,
        )

        state_labels = dict(Appointment._fields['state'].selection)
        type_labels = dict(Appointment._fields['appointment_type'].selection)
        upcoming_recs = Appointment.search(
            base_domain + [('state', 'in', ('draft', 'confirmed', 'checked_in', 'in_progress'))],
            order='is_emergency desc, scheduled_start asc',
            limit=8,
        )
        upcoming_list = [
            {
                'id': a.id,
                'name': a.name,
                'pet_name': a.pet_id.name,
                'owner_name': a.owner_id.display_name,
                'type_label': type_labels.get(a.appointment_type, a.appointment_type),
                'staff_name': a.staff_user_id.name if a.staff_user_id else '',
                'scheduled_local': a._format_local_start(),
                'is_emergency': a.is_emergency,
                'is_reactive': a.pet_is_reactive,
                'state': a.state,
                'state_label': state_labels.get(a.state, a.state),
            }
            for a in upcoming_recs
        ]

        return {
            'user_name': user.name,
            'kpis': {
                'today': today_count,
                'upcoming': upcoming_count,
                'completed': completed_count,
                'cancelled': cancelled_count,
                'emergency': emergency_count,
                'grooming': grooming_count,
            },
            'domains': {
                'today': [('scheduled_start', '>=', fields.Datetime.to_string(start_utc)), ('scheduled_start', '<=', fields.Datetime.to_string(end_utc)), ('state', '!=', 'cancelled')],
                'upcoming': [('scheduled_start', '>', fields.Datetime.to_string(now_utc)), ('state', 'in', ['draft', 'confirmed'])],
            },
            'staff_workload': staff_workload,
            'upcoming_list': upcoming_list,
        }
