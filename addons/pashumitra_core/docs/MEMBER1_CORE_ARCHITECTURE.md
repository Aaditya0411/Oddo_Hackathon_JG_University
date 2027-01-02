# PashuMitra Core (`pashumitra_core`) — Member 1 Architecture & Documentation

## 1. Overview
`pashumitra_core` is the foundation module for **PashuMitra — Pet Care & Veterinary Clinic Management System** (Odoo `20.0`, Python `3.12.7`, PostgreSQL `17.12`).

It has **zero dependencies** on `pashumitra_appointment`, `pashumitra_medical`, or `pashumitra_finance`.

**Manifest dependencies:** `base`, `mail`, `contacts`, `portal`, `crm`.

---

## 2. Dependency Direction
```text
                    pashumitra_core
                 /         |         \
                v          v          v
pashumitra_appointment  pashumitra_medical  pashumitra_finance
```

---

## 3. Data Models & Relationships

### `res.partner` (Inherited Pet Owner)
- `is_pet_owner` (`Boolean`) — marks registered clinic pet owners.
- `owner_registration_date` (`Date`, default today).
- `emergency_contact_name` (`Char`), `emergency_contact_phone` (`Char`).
- `pet_ids` (`One2many -> pet.pet.owner_id`).
- `pet_count` (`Integer`, computed via `_read_group`).
- `clinic_notes` (`Text`, `groups="pashumitra_core.group_pashumitra_staff"` — never exposed on portal).
- `duplicate_owner_warning` (`Char`, computed non-blocking warning matching normalized email/phone).
- Smart button: `action_view_pets()`.

### `pet.pet`
Inherits: `mail.thread`, `mail.activity.mixin`, `portal.mixin`, `image.mixin`.
- `pet_code` (`Char`, sequence `PET/%(year)s/`, readonly).
- `name` (`Char`, required), `owner_id` (`Many2one -> res.partner`, required, `ondelete='restrict'`).
- `company_id` (`Many2one -> res.company`, required).
- `registration_date` (`Date`, default today, readonly).
- `species` (`dog`, `cat`, `bird`, `rabbit`, `reptile`, `other`).
- `breed`, `gender` (`male`, `female`, `unknown`), `is_neutered`, `color`.
- `date_of_birth` (validated `<= today`), `age_display` (dynamic, non-stored via `relativedelta`).
- `weight` (`Float(6,2)`, DB constraint `CHECK(weight >= 0)`).
- `microchip_number` (normalized uppercase/stripped, partial `models.UniqueIndex` per company).
- `temperament` (`calm`, `friendly`, `shy`, `anxious`, `reactive`) + stored `is_reactive` flag.
- `allergies`, `special_care_instructions`.
- `internal_notes` (`Text`, `groups="pashumitra_core.group_pashumitra_vet,pashumitra_core.group_pashumitra_manager"`).
- `document_ids` (`One2many -> pet.document.pet_id`), `document_count`, `action_view_documents()`.
- Portal URL: `/my/pets/<id>`.
- Extension hook: `_get_portal_pet_sections()`.

### `pet.document`
- `name`, `document_type` (`vaccination`, `medical`, `prescription`, `lab`, `insurance`, `other`).
- `pet_id` (`Many2one -> pet.pet`, `ondelete='cascade'`).
- `owner_id`, `company_id` (stored `related`, `related_sudo=False`).
- `file` (`Binary(attachment=True)` — Odoo 20.0 `BinaryValue` / `BinaryBytes`), `filename`.
- `upload_date` (readonly today), `expiry_date` (validated `>= upload_date`), `expiry_status` (`no_expiry`, `valid`, `expiring_soon` <= 30d, `expired`; searchable).
- `description`, `uploaded_by_id`, `is_portal_visible` (explicit opt-in `False` by default).

### `pashumitra.enquiry`
Inherits: `mail.thread`, `mail.activity.mixin`.
- `name` (sequence `ENQ/%(year)s/`), `customer_name`, `email` (normalized/validated), `phone`, `address`.
- `enquiry_type` (`general`, `consultation`, `grooming`, `vaccination`, `boarding`, `emergency`, `other`).
- `source` (`walk_in`, `phone`, `website`, `referral`, `social`, `other`).
- `existing_partner_id` (optional manual existing owner selection).
- `pet_name`, `pet_species`, `pet_breed`, `pet_gender`, `pet_date_of_birth`, `pet_microchip_number`.
- `state` workflow: `new` → `contacted` (`In Progress`) → `converted` / `lost` (`Cancelled`), reset to `new` when `lost`.
- `lead_id` (`Many2one -> crm.lead`, `models.UniqueIndex` prevents two enquiries sharing one lead).
- `partner_id`, `pet_id`, `is_converted`, `conversion_date`.

### `pashumitra.dashboard` (`AbstractModel`)
- `get_dashboard_data()` — checks `group_pashumitra_staff`, returns live ORM counts, species breakdown, enquiry overview (only for roles with enquiry read access), recent records, and `integration_cards`.
- Extension hook: `_get_integration_cards()`.

---

## 4. Odoo 20.0 Security & Role-Permission Matrix
Uses Odoo 20.0's unified `ir.access` (`security/ir.access.csv`) and `res.groups.privilege` (`privilege_id`). No `ir.model.access.csv`, no `ir.rule`, no blanket `base.group_user` CRUD.

| Model | Portal (`base.group_portal`) | Caretaker | Groomer | Front Desk | Veterinarian | Manager | Global Restriction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `pet.pet` | `r` (own `owner_id`) | `r` | `r` | `cru` | `cru` | `crud` | `crud` `company_id in company_ids` |
| `pet.document` | `r` (own + `is_portal_visible`) | `r` | `r` | `cru` | `crud` | `crud` | `crud` `company_id in company_ids` |
| `pashumitra.enquiry` | *(denied)* | *(denied)* | *(denied)* | `cru` | `r` | `crud` | `crud` `company_id in company_ids` |
| `res.partner` *(additive)* | *(base Odoo)* | `r` | `r` | `cru` | `r` | `group_partner_manager` | *(existing Odoo rules)* |

CRM integration uses native Odoo groups (`Front Desk` implies `sales_team.group_sale_salesman`; `Manager` implies `sales_team.group_sale_manager`) — zero `sudo()` needed for CRM leads.

Sensitive fields:
- `pet.pet.internal_notes` → `Veterinarian`, `Manager` only.
- `res.partner.clinic_notes` → `group_pashumitra_staff` only.

---

## 5. Enquiry-to-CRM & Conversion Workflow
1. Log enquiry (`ENQ/YYYY/XXXX`), optionally transition `New` → `In Progress` (`contacted`).
2. Click **Create CRM Lead** to create and link a `crm.lead` opportunity (guarded against duplicates by `lead_id` + `UniqueIndex`).
3. Click **Convert to Owner & Pet**:
   - Row-locked (`SELECT ... FOR UPDATE`) inside `env.cr.savepoint()` (transactional rollback on failure).
   - Uses `existing_partner_id` if explicitly selected; otherwise deduplicates `res.partner` by normalized email or normalized phone digits within `[company_id, False]`.
   - Raises `UserError` on conflicting email vs phone matches.
   - Safe pet handling: both `pet_name` and `pet_species` empty → owner-only; only one set → `ValidationError`; both set → deduplicates existing pet by microchip or `(owner_id, name, species)` before creating `pet.pet`.
   - Updates linked CRM lead with `partner_id` and marks opportunity `won` via `action_set_won()`.

---

## 6. Customer Portal Routes & Security
| Route | Description | Access Check |
| :--- | :--- | :--- |
| `/my/pashumitra` | Owner dashboard (welcome, pet count, cards, shared docs) | `auth='user'`, scoped to `user.partner_id` |
| `/my/pets` | Owner's pet list | `auth='user'`, scoped to `user.partner_id` |
| `/my/pets/<int:pet_id>` | Pet profile + extension anchors | `_check_pet_ownership()` before rendering; redirects on deny |
| `/my/documents` | Shared documents list | `auth='user'`, `owner_id` + `is_portal_visible=True` |
| `/my/documents/<int:doc_id>/download` | Attachment download (`attachment` + `nosniff`) | `_check_document_ownership()` → HTTP 403 on deny |
| `/my/documents/<int:doc_id>/preview` | Inline preview (safe MIME types only, else attachment) | `_check_document_ownership()` → HTTP 403 on deny |
| `/my/pashumitra/profile` | Read-only owner profile + link to `/my/account` | `auth='user'`, scoped to `user.partner_id` |

---

## 7. Installation, Upgrade & Testing

```powershell
# Fresh install on a test database (replace <DB_USER> and <DB_PASSWORD>)
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> --db_password=<DB_PASSWORD> --db_host=127.0.0.1 --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_core_test -i pashumitra_core --stop-after-init --no-http

# Upgrade existing database
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> --db_password=<DB_PASSWORD> --db_host=127.0.0.1 --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_core_test -u pashumitra_core --stop-after-init --no-http
```

## 8. Known Limitations
- `markdown2` Python package is not installed in the local venv (`mail` emits a non-blocking warning).
- Portal profile editing delegates to standard Odoo `/my/account` (core clinic fields like emergency contact are maintained by clinic staff or future portal form extension).
- Live interactive browser click-through testing of the OWL dashboard JS bundle was not executed via headless browser; backend RPC (`get_dashboard_data()`), asset registration, and XML/JS compilation were verified.
