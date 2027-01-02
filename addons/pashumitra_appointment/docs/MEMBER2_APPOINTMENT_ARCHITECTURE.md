# PashuMitra Appointments & Grooming — Architecture (Member 2)

- **Module:** `pashumitra_appointment`
- **Odoo Version:** `20.0` (Python `3.12.7`, PostgreSQL `17.12`)
- **Dependencies:** `['pashumitra_core', 'calendar']` (zero dependency on Medical or Finance)

## Models
1. **`pashumitra.appointment`** — Core consultation, vaccination, follow-up, emergency, and grooming booking model. Inherits `mail.thread`, `mail.activity.mixin`, `portal.mixin`. Syncs with `calendar.event`. Sequence: `APT/%(year)s/`.
2. **`pashumitra.clinic.resource`** — Consultation rooms (`CR-*`) and grooming bays (`GB-*`), unique `(code, company_id)`.
3. **`pashumitra.grooming.service`** — Grooming service catalog (`duration_hours`, `suitable_for_reactive`), unique `(code, company_id)`.
4. **`pashumitra.staff.availability`** — Weekly recurring shift windows (`day_of_week`, `start_hour`, `end_hour`) evaluated in staff timezone.
5. **`pashumitra.appointment.reminder`** — Timezone-aware reminder history with `UniqueIndex(appointment_id, channel, reminder_window)` to prevent duplicates.
6. **`res.users` (inherit)** — Adds `pashumitra_is_senior_groomer` and `pashumitra_specialty`.
7. **`pet.pet` & `res.partner` (inherit)** — Adds `appointment_ids`, `appointment_count`, and smart button `action_view_appointments()`.
8. **`pashumitra.dashboard` (inherit)** — Appends *Today's Appointments* and *Active Emergencies* cards to Core dashboard.
9. **`pashumitra.appointment.dashboard` (`AbstractModel`)** — Live ORM data provider for the OWL 3 dashboard (`pashumitra_appointment.dashboard`).

## Concurrency-Safe Double-Booking Prevention
Before checking overlaps for active bookings (`confirmed`, `checked_in`, `in_progress`), `_acquire_booking_locks()` acquires PostgreSQL transaction-scoped advisory locks (`pg_advisory_xact_lock`) in deterministic **sorted order** for `(company_id, 'staff', id)`, `(company_id, 'resource', id)`, and `(company_id, 'pet', id)`. This prevents both race-condition double-bookings and deadlocks without requiring extra PostgreSQL extensions.
