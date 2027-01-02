from odoo import fields, models


class PashumitraAppointmentReminder(models.Model):
    _name = 'pashumitra.appointment.reminder'
    _description = 'Appointment Reminder History'
    _order = 'sent_at desc, id desc'
    _check_company_auto = True

    appointment_id = fields.Many2one(
        comodel_name='pashumitra.appointment',
        string='Appointment',
        required=True,
        ondelete='cascade',
        index=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        related='appointment_id.company_id',
        store=True,
        index=True,
        related_sudo=False,
    )
    channel = fields.Selection(
        selection=[
            ('email', 'Email'),
            ('activity', 'Staff Activity'),
        ],
        string='Channel',
        required=True,
    )
    reminder_window = fields.Char(
        string='Reminder Window',
        required=True,
        help='Identifier preventing duplicate reminders (e.g. 24h, manual-YYYYMMDD).',
    )
    recipient_email = fields.Char(string='Recipient Email')
    sent_at = fields.Datetime(string='Sent At', default=fields.Datetime.now, readonly=True)
    state = fields.Selection(
        selection=[
            ('sent', 'Sent'),
            ('skipped', 'Skipped'),
            ('failed', 'Failed'),
        ],
        string='Status',
        required=True,
        default='sent',
    )
    details = fields.Char(string='Details')

    _unique_reminder = models.UniqueIndex(
        '(appointment_id, channel, reminder_window)',
        'A reminder for this appointment, channel, and window has already been recorded.',
    )
