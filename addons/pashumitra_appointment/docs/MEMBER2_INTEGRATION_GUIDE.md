# PashuMitra Member 2 — Integration Guide

## Integration with Core (`pashumitra_core`)
- Reads verified `pet.pet` fields: `owner_id`, `company_id`, `temperament`, `is_reactive`, `allergies`.
- Adds smart buttons on `pashumitra_core.view_pet_pet_form` and `pashumitra_core.view_partner_form_pashumitra`.
- Extends `pashumitra.dashboard._get_integration_cards()`.
- Extends `pashumitra_core.portal_pet_detail` via `//div[@id='pet_portal_appointments']`.
- Registers `portal.entry` card **My Appointments** (`/my/appointments`, `appointment_count`).

## Contracts for Members 3 & 4
- **Member 3 (`pashumitra_medical`):** May optionally reference `pashumitra.appointment` (`Many2one`) from medical records/consultations without creating circular dependencies (`medical` may depend on `pashumitra_appointment` only if optional bridge or kept independent on `pet.pet`).
- **Member 4 (`pashumitra_finance`):** May link completed appointments and `grooming_service_ids` when generating `account.move` invoices with service-specific GST rules.
