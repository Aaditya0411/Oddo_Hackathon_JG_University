# PashuMitra Medical & Boarding (`pashumitra_medical`) — Documentation

- **Module:** `pashumitra_medical` (Member 3)
- **Odoo Version:** `20.0` (Python `3.12.7`, PostgreSQL `17.12`)
- **Dependencies:** `['pashumitra_core', 'pashumitra_appointment', 'product']` (zero stock mutation; Member 4 owns inventory)

## Implemented Models
1. **`pet.medical.record`** (`MED/%(year)s/`) — links `pet.pet`, `res.partner`, `pashumitra.appointment`, symptoms/diagnosis/treatment, follow-up date validation, attachments, chatter, workflow (`draft → confirmed → completed / cancelled`), Vet/Manager `internal_notes`.
2. **`pet.prescription`** (`RX/%(year)s/`) & **`pet.prescription.line`** — multi-line medicines with optional `product.product` reference (no stock deduction), printable report `pashumitra_medical.report_pet_prescription`.
3. **`pet.vaccination`** (`VAC/%(year)s/`) — vaccine type/batch/certificate (`BinaryValue`), due date validation, dynamic & searchable `due_status` (`upcoming`, `due_soon`, `overdue`, `completed`), daily reminder cron with duplicate guard (`reminder_sent_at`).
4. **`pet.weight.history`** — logs weight (`> 0`) and automatically syncs latest reading to Core `pet.pet.weight`.
5. **`pet.kennel`** — boarding kennels/suites (`KS-01`, `KM-01`, `KL-01`, `CS-01`, `ISO-01`), unique `(code, company_id)`.
6. **`pet.boarding`** (`BRD/%(year)s/`) — lifecycle (`draft → confirmed → checked_in → checked_out / cancelled`), PostgreSQL `pg_advisory_xact_lock` + fresh-cursor kennel overlap prevention, plus:
   - `pet.boarding.feeding` (meal checklist)
   - `pet.boarding.medication` (medication checklist)
   - `pet.boarding.photo` (`BinaryValue` photos with `is_portal_visible`)
7. **`pet.pet` (inherit)** — smart buttons for Medical, Vaccines, Rx, Boarding, Weights + printable Digital Health Card report.
8. **`pashumitra.dashboard` (inherit)** — adds *Active Boardings* and *Overdue Vaccines* integration cards.
9. **`pashumitra.medical.dashboard` (`AbstractModel`)** — OWL 3 dashboard (`proxy` + `this.`) at `pashumitra_medical.dashboard`.

## Portal Routes & Anchors
- Extends `pashumitra_core.portal_pet_detail` via `#pet_portal_medical` & `#pet_portal_boarding`.
- `/my/pets/<int:pet_id>/health-card` — owner-scoped Digital Health Card.
- `/my/boarding/<int:boarding_id>/photo/<int:photo_id>` — owner + `is_portal_visible=True` gated photo download (`nosniff`).

## Security (`security/ir.access.csv`, loaded last)
- Multi-company `crud` restriction on every model.
- Portal users have read-only access to own issued prescriptions, non-cancelled vaccinations, weight history, boarding stays, and portal-visible boarding photos. Portal users are denied `pet.medical.record`.
- `internal_notes` restricted to Veterinarian & Manager (or Staff for boarding notes).
