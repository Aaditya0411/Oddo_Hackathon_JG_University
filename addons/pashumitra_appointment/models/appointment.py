import hashlib
from datetime import timedelta
from zoneinfo import ZoneInfo

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

ACTIVE_BOOKING_STATES = ('confirmed', 'checked_in', 'in_progress')

VALID_TRANSITIONS = {
    'draft': {'confirmed', 'cancelled'},
    'confirmed': {'checked_in', 'in_progress', 'cancelled', 'no_show'},
    'checked_in': {'in_progress', 'cancelled', 'no_show'},
    'in_progress': {'completed', 'cancelled'},
    'completed': set(),
    'cancelled': {'draft'},
    'no_show': {'draft', 'confirmed'},
}


def _advisory_lock_key(company_id: int, kind: str, entity_id: int) -> int:
    raw = f'pashumitra_apt:{company_id}:{kind}:{entity_id}'.encode('utf-8')
    digest = hashlib.blake2b(raw, digest_size=8).digest()
    return int.from_bytes(digest, byteorder='big', signed=True)


class PashumitraAppointment(models.Model):
    _name = 'pashumitra.appointment'
    _description = 'Veterinary & Grooming Appointment'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'portal.mixin']
    _order = 'scheduled_start desc, id desc'
    _rec_names_search = ('name', 'pet_id', 'owner_id')
    _check_company_auto = True

    name = fields.Char(
        string='Appointment Ref',
        required=True,
        readonly=True,
        copy=False,
        default=lambda self: _('New'),
        index=True,
    )
    pet_id = fields.Many2one(
        comodel_name='pet.pet',
        string='Pet',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    owner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Owner',
        required=True,
        ondelete='restrict',
        index=True,
        tracking=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    # Directly read verified Core pet.pet fields (no sudo bypass)
    pet_temperament = fields.Selection(
        related='pet_id.temperament',
        string='Temperament',
        readonly=True,
        related_sudo=False,
    )
    pet_is_reactive = fields.Boolean(
        related='pet_id.is_reactive',
        string='Reactive Pet',
        store=True,
        readonly=True,
        related_sudo=False,
    )
    pet_allergies = fields.Text(
        related='pet_id.allergies',
        string='Allergies',
        readonly=True,
        related_sudo=False,
    )
    requires_special_handling = fields.Boolean(
        string='Special Handling Required',
        compute='_compute_requires_special_handling',
        store=True,
    )

    appointment_type = fields.Selection(
        selection=[
            ('consultation', 'Veterinary Consultation'),
            ('grooming', 'Grooming'),
            ('vaccination', 'Vaccination'),
            ('follow_up', 'Follow-up'),
            ('emergency', 'Emergency'),
        ],
        string='Appointment Type',
        required=True,
        default='consultation',
        tracking=True,
    )
    is_emergency = fields.Boolean(
        string='Emergency',
        default=False,
        tracking=True,
    )
    is_walk_in = fields.Boolean(
        string='Walk-in',
        default=False,
        tracking=True,
    )
    priority = fields.Selection(
        selection=[
            ('normal', 'Normal'),
            ('high', 'High'),
            ('urgent', 'Urgent'),
        ],
        string='Priority',
        required=True,
        default='normal',
        tracking=True,
    )
    scheduled_start = fields.Datetime(
        string='Start Time',
        required=True,
        default=lambda self: fields.Datetime.now() + timedelta(hours=1),
        index=True,
        tracking=True,
    )
    duration_hours = fields.Float(
        string='Duration (hrs)',
        required=True,
        default=0.5,
        tracking=True,
    )
    scheduled_stop = fields.Datetime(
        string='End Time',
        compute='_compute_scheduled_stop',
        store=True,
        index=True,
    )
    staff_user_id = fields.Many2one(
        comodel_name='res.users',
        string='Assigned Staff',
        domain="[('share', '=', False)]",
        index=True,
        tracking=True,
    )
    reassigned_from_id = fields.Many2one(
        comodel_name='res.users',
        string='Reassigned From',
        readonly=True,
        copy=False,
    )
    resource_id = fields.Many2one(
        comodel_name='pashumitra.clinic.resource',
        string='Room / Grooming Bay',
        domain="[('company_id', '=', company_id), ('active', '=', True)]",
        index=True,
        tracking=True,
    )
    calendar_event_id = fields.Many2one(
        comodel_name='calendar.event',
        string='Calendar Event',
        readonly=True,
        copy=False,
        ondelete='set null',
    )

    # Grooming fields
    grooming_service_ids = fields.Many2many(
        comodel_name='pashumitra.grooming.service',
        string='Grooming Services',
        domain="[('company_id', '=', company_id), ('active', '=', True)]",
    )
    grooming_status = fields.Selection(
        selection=[
            ('not_applicable', 'N/A'),
            ('pending', 'Pending'),
            ('in_progress', 'In Progress'),
            ('done', 'Done'),
        ],
        string='Grooming Status',
        default='not_applicable',
        tracking=True,
    )
    grooming_notes = fields.Text(
        string='Grooming Notes (Internal)',
        groups='pashumitra_core.group_pashumitra_staff',
    )

    # Notes
    reason = fields.Char(string='Reason / Chief Complaint')
    owner_notes = fields.Text(
        string='Owner Notes',
        help='Visible to the pet owner on the customer portal.',
    )
    internal_notes = fields.Text(
        string='Internal Staff Notes',
        groups='pashumitra_core.group_pashumitra_staff',
        help='Confidential internal clinic notes. Never visible on the customer portal.',
    )

    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('checked_in', 'Checked In'),
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
            ('no_show', 'No Show'),
        ],
        string='Status',
        required=True,
        default='draft',
        tracking=True,
        copy=False,
    )

    # Reminders
    reminder_sent_at = fields.Datetime(
        string='Last Reminder Sent',
        readonly=True,
        copy=False,
    )
    reminder_ids = fields.One2many(
        comodel_name='pashumitra.appointment.reminder',
        inverse_name='appointment_id',
        string='Reminder History',
    )
    reminder_count = fields.Integer(
        string='Reminders Sent',
        compute='_compute_reminder_count',
    )

    _check_duration_positive = models.Constraint(
        'CHECK(duration_hours > 0 AND duration_hours <= 12)',
        'Appointment duration must be between 0 and 12 hours.',
    )

    @api.depends('pet_is_reactive', 'pet_temperament')
    def _compute_requires_special_handling(self):
        for apt in self:
            apt.requires_special_handling = bool(apt.pet_is_reactive or apt.pet_temperament == 'anxious')

    @api.depends('scheduled_start', 'duration_hours')
    def _compute_scheduled_stop(self):
        for apt in self:
            if apt.scheduled_start and apt.duration_hours:
                apt.scheduled_stop = apt.scheduled_start + timedelta(hours=apt.duration_hours)
            else:
                apt.scheduled_stop = False

    def _compute_reminder_count(self):
        counts = dict(
            self.env['pashumitra.appointment.reminder']._read_group(
                domain=[('appointment_id', 'in', self.ids), ('state', '=', 'sent')],
                groupby=['appointment_id'],
                aggregates=['__count'],
            )
        )
        for apt in self:
            apt.reminder_count = counts.get(apt, 0)

    def _compute_access_url(self):
        super()._compute_access_url()
        for apt in self:
            apt.access_url = f'/my/appointments/{apt.id}'

    @api.onchange('pet_id')
    def _onchange_pet_id(self):
        if self.pet_id:
            self.owner_id = self.pet_id.owner_id
            if not self.company_id:
                self.company_id = self.pet_id.company_id

    @api.onchange('appointment_type')
    def _onchange_appointment_type(self):
        if self.appointment_type == 'emergency':
            self.is_emergency = True
            self.priority = 'urgent'
        elif self.appointment_type == 'grooming':
            if self.grooming_status == 'not_applicable':
                self.grooming_status = 'pending'
        else:
            if self.grooming_status != 'not_applicable':
                self.grooming_status = 'not_applicable'

    @api.onchange('grooming_service_ids')
    def _onchange_grooming_service_ids(self):
        if self.grooming_service_ids and self.appointment_type == 'grooming':
            total = sum(self.grooming_service_ids.mapped('duration_hours'))
            if total > 0:
                self.duration_hours = total

    @api.constrains('pet_id', 'owner_id')
    def _check_pet_owner_match(self):
        for apt in self:
            if apt.pet_id and apt.owner_id and apt.pet_id.owner_id != apt.owner_id:
                raise ValidationError(_(
                    'Selected owner (%(owner)s) does not match the registered owner of %(pet)s (%(actual)s).',
                    owner=apt.owner_id.display_name,
                    pet=apt.pet_id.display_name,
                    actual=apt.pet_id.owner_id.display_name,
                ))

    @api.constrains('resource_id', 'appointment_type')
    def _check_resource_type(self):
        for apt in self:
            if not apt.resource_id:
                continue
            if apt.appointment_type == 'grooming' and apt.resource_id.resource_type != 'grooming_bay':
                raise ValidationError(_('Grooming appointments must use a Grooming Bay resource.'))
            if apt.appointment_type != 'grooming' and apt.resource_id.resource_type != 'consultation_room':
                raise ValidationError(_('Veterinary appointments must use a Consultation Room resource.'))

    # ------------------------------------------------------------------
    # Concurrency-safe advisory locking & conflict checks
    # ------------------------------------------------------------------

    def _acquire_booking_locks(self):
        """Acquire deterministic PostgreSQL transaction-scoped advisory locks."""
        keys = set()
        for apt in self:
            cid = apt.company_id.id or self.env.company.id
            if apt.staff_user_id:
                keys.add(_advisory_lock_key(cid, 'staff', apt.staff_user_id.id))
            if apt.resource_id:
                keys.add(_advisory_lock_key(cid, 'resource', apt.resource_id.id))
            if apt.pet_id:
                keys.add(_advisory_lock_key(cid, 'pet', apt.pet_id.id))
        for key in sorted(keys):
            self.env.cr.execute('SELECT pg_advisory_xact_lock(%s)', (key,))

    def _has_overlap(self, extra_domain, start_dt, stop_dt, exclude_id):
        """Check for overlapping active bookings across both current tx and latest committed rows.

        Odoo runs transactions at REPEATABLE READ, so a transaction waiting on
        pg_advisory_xact_lock could hold a stale snapshot taken before the lock
        holder committed. Checking via a fresh cursor after acquiring the lock
        guarantees visibility of newly committed bookings.
        """
        domain = [
            ('id', '!=', exclude_id),
            ('company_id', '=', self.company_id.id),
            ('state', 'in', ACTIVE_BOOKING_STATES),
            ('scheduled_start', '<', stop_dt),
            ('scheduled_stop', '>', start_dt),
        ] + extra_domain
        local_hit = self.sudo().search(domain, limit=1)
        if local_hit:
            return local_hit
        with self.env.registry.cursor() as chk_cr:
            chk_env = api.Environment(chk_cr, self.env.uid, self.env.context)
            remote_hit = chk_env['pashumitra.appointment'].sudo().search(domain, limit=1)
            if remote_hit:
                # Return a lightweight display proxy string holder via browse on main env
                # (may not exist in stale snapshot, so return (name, start, stop) tuple!).
                return (remote_hit.name, remote_hit.scheduled_start, remote_hit.scheduled_stop)
        return False

    def _validate_booking_slot(self, check_availability=True):
        """Validate staff shift availability and absence of double-bookings under lock."""
        self._acquire_booking_locks()
        Availability = self.env['pashumitra.staff.availability']
        for apt in self:
            if apt.state not in ACTIVE_BOOKING_STATES:
                continue
            if not apt.scheduled_start or not apt.scheduled_stop or apt.scheduled_stop <= apt.scheduled_start:
                raise ValidationError(_('Appointment end time must be after start time.'))

            # Check shift availability (emergency walk-ins may bypass regular shift hours).
            if check_availability and apt.staff_user_id and not (apt.is_emergency and apt.is_walk_in):
                if not Availability._is_staff_available(apt.staff_user_id, apt.scheduled_start, apt.scheduled_stop, apt.company_id):
                    raise ValidationError(_(
                        '%(staff)s is not scheduled as available during this time slot.',
                        staff=apt.staff_user_id.display_name,
                    ))

            # Check staff conflict
            if apt.staff_user_id:
                conflict = apt._has_overlap([('staff_user_id', '=', apt.staff_user_id.id)], apt.scheduled_start, apt.scheduled_stop, apt.id)
                if conflict:
                    c_name, c_start, c_stop = (conflict.name, conflict.scheduled_start, conflict.scheduled_stop) if not isinstance(conflict, tuple) else conflict
                    raise ValidationError(_(
                        'Double-booking conflict: %(staff)s is already booked for %(ref)s (%(start)s – %(stop)s).',
                        staff=apt.staff_user_id.display_name,
                        ref=c_name,
                        start=c_start,
                        stop=c_stop,
                    ))

            # Check room / bay conflict
            if apt.resource_id:
                conflict = apt._has_overlap([('resource_id', '=', apt.resource_id.id)], apt.scheduled_start, apt.scheduled_stop, apt.id)
                if conflict:
                    c_name, c_start, c_stop = (conflict.name, conflict.scheduled_start, conflict.scheduled_stop) if not isinstance(conflict, tuple) else conflict
                    raise ValidationError(_(
                        'Resource conflict: %(res)s is already allocated to %(ref)s (%(start)s – %(stop)s).',
                        res=apt.resource_id.display_name,
                        ref=c_name,
                        start=c_start,
                        stop=c_stop,
                    ))

            # Check pet conflict
            conflict = apt._has_overlap([('pet_id', '=', apt.pet_id.id)], apt.scheduled_start, apt.scheduled_stop, apt.id)
            if conflict:
                c_name = conflict[0] if isinstance(conflict, tuple) else conflict.name
                raise ValidationError(_(
                    'Pet conflict: %(pet)s already has overlapping appointment %(ref)s.',
                    pet=apt.pet_id.display_name,
                    ref=c_name,
                ))

    # ------------------------------------------------------------------
    # Reactive pet senior groomer assignment
    # ------------------------------------------------------------------

    def _find_available_senior_groomer(self):
        self.ensure_one()
        groomer_group = self.env.ref('pashumitra_core.group_pashumitra_groomer')
        # Narrow sudo solely to enumerate internal senior groomer accounts for assignment.
        candidates = self.env['res.users'].sudo().search([
            ('active', '=', True),
            ('share', '=', False),
            ('pashumitra_is_senior_groomer', '=', True),
            ('group_ids', 'in', groomer_group.id),
            ('company_ids', 'in', self.company_id.id),
        ], order='id')
        Availability = self.env['pashumitra.staff.availability'].sudo()
        for cand in candidates:
            if not self.is_emergency and not Availability._is_staff_available(cand, self.scheduled_start, self.scheduled_stop, self.company_id):
                continue
            if self._has_overlap([('staff_user_id', '=', cand.id)], self.scheduled_start, self.scheduled_stop, self.id):
                continue
            return cand
        return self.env['res.users']

    def _ensure_senior_groomer_for_reactive_pet(self):
        for apt in self:
            if apt.appointment_type != 'grooming' or not apt.pet_is_reactive:
                continue
            if apt.staff_user_id and apt.staff_user_id.sudo().pashumitra_is_senior_groomer:
                continue
            senior = apt._find_available_senior_groomer()
            if senior:
                old_staff = apt.staff_user_id
                vals = {'staff_user_id': senior.id}
                if old_staff and old_staff != senior:
                    vals['reassigned_from_id'] = old_staff.id
                apt.with_context(skip_reactive_check=True).write(vals)
                if old_staff:
                    apt.message_post(body=_(
                        'Reactive pet detected: reassigned from %(old)s to senior groomer %(new)s.',
                        old=old_staff.display_name,
                        new=senior.display_name,
                    ))
                else:
                    apt.message_post(body=_(
                        'Reactive pet detected: auto-assigned to senior groomer %(new)s.',
                        new=senior.display_name,
                    ))
            elif apt.staff_user_id and not apt.staff_user_id.sudo().pashumitra_is_senior_groomer:
                raise UserError(_(
                    '%(pet)s is flagged as a reactive pet. Please assign an available Senior Groomer before confirming.',
                    pet=apt.pet_id.display_name,
                ))

    def action_reassign_senior_groomer(self):
        self.ensure_one()
        if self.appointment_type != 'grooming':
            raise UserError(_('Senior groomer reassignment applies only to grooming appointments.'))
        senior = self._find_available_senior_groomer()
        if not senior:
            raise UserError(_('No available Senior Groomer found for this time slot.'))
        old_staff = self.staff_user_id
        self.with_context(skip_reactive_check=True).write({
            'staff_user_id': senior.id,
            'reassigned_from_id': old_staff.id if old_staff and old_staff != senior else self.reassigned_from_id.id,
        })
        self.message_post(body=_(
            'Reassigned grooming appointment to senior groomer %(new)s.',
            new=senior.display_name,
        ))

    # ------------------------------------------------------------------
    # ORM overrides & calendar sync
    # ------------------------------------------------------------------

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('pashumitra.appointment') or _('New')
            if vals.get('pet_id') and not vals.get('owner_id'):
                pet = self.env['pet.pet'].browse(vals['pet_id'])
                vals['owner_id'] = pet.owner_id.id
            if vals.get('appointment_type') == 'emergency':
                vals['is_emergency'] = True
                vals['priority'] = 'urgent'
            if vals.get('appointment_type') == 'grooming' and vals.get('grooming_status', 'not_applicable') == 'not_applicable':
                vals['grooming_status'] = 'pending'
        return vals_list

    @api.model_create_multi
    def create(self, vals_list):
        appointments = super().create(vals_list)
        if not self.env.context.get('skip_reactive_check'):
            appointments._ensure_senior_groomer_for_reactive_pet()
        active = appointments.filtered(lambda a: a.state in ACTIVE_BOOKING_STATES)
        if active:
            active._validate_booking_slot()
            active._sync_calendar_event()
        return appointments

    def write(self, vals):
        if 'state' in vals:
            target = vals['state']
            for apt in self:
                if target != apt.state and target not in VALID_TRANSITIONS.get(apt.state, set()):
                    raise UserError(_(
                        'Invalid status transition from %(old)s to %(new)s.',
                        old=apt.state,
                        new=target,
                    ))
        if vals.get('appointment_type') == 'emergency':
            vals = dict(vals, is_emergency=True, priority='urgent')
        res = super().write(vals)
        if not self.env.context.get('skip_reactive_check') and (
            {'pet_id', 'staff_user_id', 'appointment_type', 'state'} & set(vals)
        ):
            self.filtered(lambda a: a.state != 'cancelled')._ensure_senior_groomer_for_reactive_pet()
        if {'scheduled_start', 'duration_hours', 'staff_user_id', 'resource_id', 'pet_id', 'state', 'is_emergency', 'is_walk_in'} & set(vals):
            active = self.filtered(lambda a: a.state in ACTIVE_BOOKING_STATES)
            if active:
                active._validate_booking_slot()
            self._sync_calendar_event()
        return res

    def _sync_calendar_event(self):
        """Create/update/remove linked Odoo calendar.event records."""
        CalendarEvent = self.env['calendar.event']
        for apt in self:
            if apt.state == 'cancelled':
                if apt.calendar_event_id:
                    apt.calendar_event_id.sudo().unlink()
                    apt.sudo().calendar_event_id = False
                continue
            if apt.state not in ACTIVE_BOOKING_STATES:
                continue
            partner_ids = [apt.owner_id.id]
            if apt.staff_user_id and apt.staff_user_id.partner_id:
                partner_ids.append(apt.staff_user_id.partner_id.id)
            event_vals = {
                'name': f'[{apt.name}] {apt.pet_id.name} ({dict(apt._fields["appointment_type"].selection).get(apt.appointment_type, apt.appointment_type)})',
                'start': apt.scheduled_start,
                'stop': apt.scheduled_stop,
                'user_id': apt.staff_user_id.id or self.env.user.id,
                'partner_ids': [(6, 0, list(set(partner_ids)))],
                'description': apt.reason or '',
            }
            if apt.calendar_event_id:
                apt.calendar_event_id.sudo().write(event_vals)
            else:
                event = CalendarEvent.sudo().create(event_vals)
                apt.sudo().calendar_event_id = event.id

    # ------------------------------------------------------------------
    # Workflow actions
    # ------------------------------------------------------------------

    def _transition_to(self, target_state, extra_vals=None):
        vals = {'state': target_state}
        if extra_vals:
            vals.update(extra_vals)
        self.write(vals)

    def action_confirm(self):
        for apt in self:
            if apt.appointment_type == 'grooming' and apt.pet_is_reactive:
                apt._ensure_senior_groomer_for_reactive_pet()
            extra = {'grooming_status': 'pending'} if apt.appointment_type == 'grooming' and apt.grooming_status == 'not_applicable' else None
            apt._transition_to('confirmed', extra)

    def action_check_in(self):
        self._transition_to('checked_in')

    def action_start(self):
        for apt in self:
            extra = {'grooming_status': 'in_progress'} if apt.appointment_type == 'grooming' else None
            apt._transition_to('in_progress', extra)

    def action_complete(self):
        for apt in self:
            extra = {'grooming_status': 'done'} if apt.appointment_type == 'grooming' else None
            apt._transition_to('completed', extra)

    def action_cancel(self):
        self._transition_to('cancelled')

    def action_no_show(self):
        self._transition_to('no_show')

    def action_reset_to_draft(self):
        self._transition_to('draft')

    # ------------------------------------------------------------------
    # Reminders (timezone-aware & duplicate-safe)
    # ------------------------------------------------------------------

    def _format_local_start(self):
        self.ensure_one()
        tz_name = self.owner_id.tz or self.company_id.partner_id.tz or 'Asia/Kolkata'
        tz = ZoneInfo(tz_name)
        local_dt = self.scheduled_start.replace(tzinfo=ZoneInfo('UTC')).astimezone(tz)
        return local_dt.strftime('%Y-%m-%d %H:%M %Z')

    def _send_reminder(self, reminder_window='24h', channel='email'):
        """Send a single reminder if not already recorded for (appointment, channel, window)."""
        Reminder = self.env['pashumitra.appointment.reminder']
        template = self.env.ref('pashumitra_appointment.mail_template_appointment_reminder', raise_if_not_found=False)
        sent_count = 0
        for apt in self:
            if apt.state != 'confirmed':
                continue
            existing = Reminder.sudo().search([
                ('appointment_id', '=', apt.id),
                ('channel', '=', channel),
                ('reminder_window', '=', reminder_window),
            ], limit=1)
            if existing:
                continue

            if channel == 'email':
                email = apt.owner_id.email
                if not email:
                    Reminder.sudo().create({
                        'appointment_id': apt.id,
                        'channel': 'email',
                        'reminder_window': reminder_window,
                        'state': 'skipped',
                        'details': 'Owner has no email address.',
                    })
                    continue
                if template:
                    template.sudo().send_mail(apt.id, force_send=False)
                Reminder.sudo().create({
                    'appointment_id': apt.id,
                    'channel': 'email',
                    'reminder_window': reminder_window,
                    'recipient_email': email,
                    'state': 'sent',
                    'details': f'Scheduled for {apt._format_local_start()}',
                })
                apt.sudo().reminder_sent_at = fields.Datetime.now()
                sent_count += 1
            elif channel == 'activity' and apt.staff_user_id:
                apt.activity_schedule(
                    'mail.mail_activity_data_todo',
                    date_deadline=apt.scheduled_start.date(),
                    summary=_('Upcoming appointment: %(ref)s (%(pet)s)', ref=apt.name, pet=apt.pet_id.name),
                    user_id=apt.staff_user_id.id,
                )
                Reminder.sudo().create({
                    'appointment_id': apt.id,
                    'channel': 'activity',
                    'reminder_window': reminder_window,
                    'state': 'sent',
                    'details': f'Activity assigned to {apt.staff_user_id.display_name}',
                })
                sent_count += 1
        return sent_count

    def action_send_manual_reminder(self):
        self.ensure_one()
        window = f'manual-{fields.Date.context_today(self).isoformat()}'
        sent = self._send_reminder(reminder_window=window, channel='email')
        if not sent:
            raise UserError(_('Reminder already sent for today (or appointment is not Confirmed / owner has no email).'))
        self.message_post(body=_('Appointment reminder email queued for %s.', self.owner_id.email))

    @api.model
    def _cron_send_upcoming_reminders(self):
        """Send 24-hour reminders for confirmed upcoming appointments (duplicate-safe)."""
        now = fields.Datetime.now()
        horizon = now + timedelta(hours=24)
        upcoming = self.search([
            ('state', '=', 'confirmed'),
            ('scheduled_start', '>=', now),
            ('scheduled_start', '<=', horizon),
        ])
        upcoming._send_reminder(reminder_window='24h', channel='email')
        upcoming._send_reminder(reminder_window='24h', channel='activity')
