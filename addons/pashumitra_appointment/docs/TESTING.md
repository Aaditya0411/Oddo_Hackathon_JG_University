# Testing Guide — `pashumitra_appointment`

Covered verification areas:
1. Fresh database install & module upgrade on `pashumitra_apt_test`.
2. Appointment creation, `APT/YYYY/XXXX` sequence, owner/pet match validation, room/bay type validation.
3. Full workflow transitions (`draft → confirmed → checked_in → in_progress → completed`, `cancelled`, `no_show`, invalid transitions blocked).
4. Staff availability checks & emergency walk-in override.
5. Double-booking prevention (staff conflict, room/bay conflict, pet conflict).
6. **True concurrent booking test** using two parallel PostgreSQL transactions/threads competing for the exact same slot (`pg_advisory_xact_lock` ensures exactly 1 commits and 1 fails).
7. Grooming services auto-duration + grooming status lifecycle.
8. Reactive pet auto-assignment and reassignment to configured senior groomer (`reassigned_from_id` + chatter audit).
9. Timezone-aware reminder scheduling, email template rendering, activity scheduling, and duplicate reminder prevention (`UniqueIndex`).
10. Portal ownership isolation (Owner A vs Owner B on `/my/appointments` and `/my/appointments/<id>`, zero internal note leakage).
11. Six-role security matrix (`Manager`, `Front Desk`, `Veterinarian`, `Groomer`, `Caretaker`, `Portal`).
12. Core dashboard integration cards + OWL 3 Appointment Dashboard live browser test (cards, click-throughs, rows, 0 JS/OWL console errors, 0 failed RPCs).
