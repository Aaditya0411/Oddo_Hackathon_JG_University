from zoneinfo import ZoneInfo

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PashumitraStaffAvailability(models.Model):
    _name = 'pashumitra.staff.availability'
    _description = 'Clinic Staff Weekly Availability'
    _order = 'user_id, day_of_week, start_hour, id'
    _check_company_auto = True

    user_id = fields.Many2one(
        comodel_name='res.users',
        string='Staff Member',
        required=True,
        domain="[('share', '=', False)]",
        index=True,
    )
    role_type = fields.Selection(
        selection=[
            ('vet', 'Veterinarian'),
            ('groomer', 'Groomer'),
        ],
        string='Role',
        required=True,
        default='vet',
    )
    day_of_week = fields.Selection(
        selection=[
            ('0', 'Monday'),
            ('1', 'Tuesday'),
            ('2', 'Wednesday'),
            ('3', 'Thursday'),
            ('4', 'Friday'),
            ('5', 'Saturday'),
            ('6', 'Sunday'),
        ],
        string='Day of Week',
        required=True,
    )
    start_hour = fields.Float(string='Start Hour (24h)', required=True, default=9.0)
    end_hour = fields.Float(string='End Hour (24h)', required=True, default=18.0)
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(string='Active', default=True)

    _check_hours_valid = models.Constraint(
        'CHECK(start_hour >= 0 AND end_hour <= 24 AND end_hour > start_hour)',
        'End hour must be greater than start hour within 0–24.',
    )

    @api.constrains('start_hour', 'end_hour')
    def _check_shift_range(self):
        for rec in self:
            if rec.start_hour < 0 or rec.end_hour > 24 or rec.end_hour <= rec.start_hour:
                raise ValidationError(_('Shift hours must be between 00:00 and 24:00, with end after start.'))

    @api.model
    def _is_staff_available(self, user, start_dt, stop_dt, company):
        """Return True if user has no shifts configured OR fits inside an active shift."""
        if not user or not start_dt or not stop_dt:
            return True
        all_shifts = self.search([
            ('user_id', '=', user.id),
            ('company_id', '=', company.id),
            ('active', '=', True),
        ])
        if not all_shifts:
            # If no schedule is configured yet for this staff member, treat as unrestricted.
            return True

        tz_name = user.tz or company.partner_id.tz or 'Asia/Kolkata'
        tz = ZoneInfo(tz_name)
        local_start = start_dt.replace(tzinfo=ZoneInfo('UTC')).astimezone(tz)
        local_stop = stop_dt.replace(tzinfo=ZoneInfo('UTC')).astimezone(tz)
        if local_start.date() != local_stop.date():
            return False

        dow = str(local_start.weekday())
        start_hr = local_start.hour + local_start.minute / 60.0
        stop_hr = local_stop.hour + local_stop.minute / 60.0
        day_shifts = all_shifts.filtered(lambda s: s.day_of_week == dow)
        return any(s.start_hour <= start_hr and stop_hr <= s.end_hour for s in day_shifts)
