# Appointment Workflow

## Status States & Valid Transitions
```text
draft -> confirmed | cancelled
confirmed -> checked_in | in_progress | cancelled | no_show
checked_in -> in_progress | cancelled | no_show
in_progress -> completed | cancelled
completed -> (terminal)
cancelled -> draft
no_show -> draft | confirmed
```
Server-side transitions are strictly enforced in `write()` via `VALID_TRANSITIONS`.

## Emergency Walk-ins
Setting `appointment_type = 'emergency'` sets `is_emergency = True` and `priority = 'urgent'`. When `is_emergency=True` and `is_walk_in=True`, regular staff shift-hour availability checks are bypassed while physical double-booking protection remains enforced.

## Calendar Sync
Active bookings (`confirmed`, `checked_in`, `in_progress`) synchronize to `calendar.event`. Cancelling removes the linked calendar event.

## Reminders
Cron `PashuMitra: Send Upcoming Appointment Reminders` runs every 15 minutes for confirmed appointments within the next 24 hours. Email times are formatted in the owner's timezone (fallback company TZ / `Asia/Kolkata`). Duplicates are blocked by both lookup and PostgreSQL `UniqueIndex(appointment_id, channel, reminder_window)`.
