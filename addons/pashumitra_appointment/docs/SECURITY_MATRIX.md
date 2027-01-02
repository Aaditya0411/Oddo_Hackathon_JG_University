# Security Matrix (`security/ir.access.csv`)

Uses Odoo 20.0 unified `ir.access` (no `ir.model.access.csv`, no `ir.rule`), loaded last in `__manifest__.py`.

| Model | Portal (`base.group_portal`) | Caretaker | Groomer | Front Desk | Veterinarian | Manager | Global Restriction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `pashumitra.appointment` | `r` (own `owner_id`) | `r` | `r` all, `u` own grooming | `cru` | `cru` | `crud` | `crud` `company_id in company_ids` |
| `pashumitra.clinic.resource` | *(denied)* | `r` | `r` | `cru` | `r` | `crud` | `crud` `company_id in company_ids` |
| `pashumitra.grooming.service` | *(denied)* | `r` | `r` | `cru` | `r` | `crud` | `crud` `company_id in company_ids` |
| `pashumitra.staff.availability` | *(denied)* | `r` | `r` | `cru` | `r` | `crud` | `crud` `company_id in company_ids` |
| `pashumitra.appointment.reminder` | *(denied)* | *(denied)* | *(denied)* | `cru` | `cr` | `crud` | `crud` `company_id in company_ids` |

## Field-Level & Portal Protection
- `internal_notes` and `grooming_notes`: `groups="pashumitra_core.group_pashumitra_staff"`.
- Portal routes `/my/appointments` and `/my/appointments/<id>` enforce ownership via `_document_check_access()` and `owner_id == request.env.user.partner_id`.
- `pashumitra.appointment.dashboard.get_dashboard_data()` requires `group_pashumitra_staff`.
