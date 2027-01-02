# PashuMitra — Integration Guide for Members 2, 3 & 4

All three downstream modules **must** depend on `pashumitra_core` (one-way dependency). Never modify files inside `addons/pashumitra_core/` without coordinating with Member 1.

---

## 1. Shared Core References
- **Owner model:** `res.partner` (`is_pet_owner`, `emergency_contact_name`, `emergency_contact_phone`, `pet_ids`, `pet_count`).
- **Pet model:** `pet.pet` (`pet_code`, `name`, `owner_id`, `species`, `breed`, `weight`, `temperament`, `is_reactive`, `allergies`, `special_care_instructions`, `internal_notes`, `document_ids`).
- **Document model:** `pet.document` (`document_type`, `pet_id`, `owner_id`, `file` as Odoo 20.0 `BinaryValue`, `expiry_date`, `is_portal_visible`).
- **Shared role XML IDs:**
  - `pashumitra_core.group_pashumitra_staff` (hidden base marker for all staff)
  - `pashumitra_core.group_pashumitra_caretaker`
  - `pashumitra_core.group_pashumitra_groomer`
  - `pashumitra_core.group_pashumitra_front_desk`
  - `pashumitra_core.group_pashumitra_vet`
  - `pashumitra_core.group_pashumitra_manager`
- **Odoo 20.0 Security Rule:** Define ALL permissions and record domains in your module's `security/ir.access.csv` (`id,name,model_id,group_id/id,operation,domain`). Do **not** use `ir.model.access.csv` or `ir.rule`. Always load `security/ir.access.csv` last in `__manifest__.py`.
- **Odoo 20.0 Binary Rule:** `fields.Binary` uses `BinaryValue` / `BinaryBytes` (from `odoo.tools`), **not** raw `bytes`.
- **Root menu XML ID:** `pashumitra_core.menu_pashumitra_root`

---

## 2. Dashboard Extension Hooks

### Option A — Server-side KPI card (simplest)
Inherit `pashumitra.dashboard` and override `_get_integration_cards()`:
```python
from odoo import api, models

class PashumitraDashboard(models.AbstractModel):
    _inherit = 'pashumitra.dashboard'

    @api.model
    def _get_integration_cards(self):
        cards = super()._get_integration_cards()
        cards.append({
            'key': 'appointments_today',
            'label': "Today's Appointments",
            'value': self.env['pashumitra.appointment'].search_count([...]),
            'action_model': 'pashumitra.appointment',
            'action_domain': [],
        })
        return cards
```

### Option B — Custom OWL widget
```js
import { registry } from "@web/core/registry";
registry.category("pashumitra_dashboard_widgets").add("my_widget", MyOwlComponent);
```

---

## 3. Customer Portal Extension Anchors

Inherit `pashumitra_core.portal_pet_detail` via QWeb XPath:
- **Summary extras:** `//div[@id='pet_portal_summary_extensions']`
- **Member 2 (Appointments & Grooming):** `//div[@id='pet_portal_appointments']`
- **Member 3 (Medical & Vaccinations):** `//div[@id='pet_portal_medical']`
- **Member 3 (Boarding & Checklists):** `//div[@id='pet_portal_boarding']`
- **Member 4 (Invoices & Packages):** `//div[@id='pet_portal_finance']`

Portal security checklist:
- Scope `ir.access.csv` rows for `base.group_portal` to `owner_id = user.partner_id.id` (or `partner_id child_of user.commercial_partner_id.id`).
- Never expose `internal_notes` or staff-only fields.
- Validate ownership in every controller before any `sudo()` call.

---

## 4. Module-Specific Notes

### Member 2 (`pashumitra_appointment`)
- Depends on: `['pashumitra_core', 'calendar']`.
- Check `pet.is_reactive` (derived from `pet.temperament == 'reactive'`) to auto-assign reactive pets to a senior groomer.
- Add smart button on `pet.pet` (`view_pet_pet_form`) and `res.partner` (`view_partner_form_pashumitra`).

### Member 3 (`pashumitra_medical`)
- Depends on: `['pashumitra_core']`.
- Link medical records, prescriptions, vaccinations, weight history, and boarding stays to `pet.pet`.
- Update `pet.weight` when a new weight log is recorded.
- Store shared certificates/reports in `pet.document` (`is_portal_visible=True` only when owner-safe).

### Member 4 (`pashumitra_finance`)
- Depends on: `['pashumitra_core', 'stock', 'account']` (and consider `l10n_in` — verified available in local Odoo 20.0).
- Use standard `account.move`, `account.tax`, and `stock.lot` models.
- Configure distinct GST tax records for veterinary healthcare vs grooming vs boarding vs pharmacy goods.
