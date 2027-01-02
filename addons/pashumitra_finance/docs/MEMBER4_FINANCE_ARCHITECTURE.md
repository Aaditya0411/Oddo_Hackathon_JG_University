# PashuMitra Inventory, Pharmacy & Finance (`pashumitra_finance`)

- **Module:** `pashumitra_finance` (Member 4)
- **Odoo Version:** `20.0` (Python `3.12.7`, PostgreSQL `17.12`)
- **Dependencies:** `['pashumitra_core', 'stock', 'account']` (zero duplicate inventory or accounting engines!)

## Features
1. **Pharmacy & Low-Stock (`product.template`):** `is_medicine`, `pashumitra_service_category`, `hsn_sac_code`, `active_ingredient`, `prescription_required`, `min_stock_qty`, dynamic/searchable `is_low_stock` derived from live `qty_available`.
2. **Batch & Expiry Tracking (`stock.lot`):** `pashumitra_expiry_date`, dynamic/searchable `pashumitra_expiry_status` (`no_expiry`, `valid`, `expiring_soon` ≤ 30d, `expired`), daily alert cron (`_cron_check_expiry_and_low_stock`) scheduling non-duplicate `mail.activity` alerts.
3. **Differentiated GST Accounting (`account.move`, `account.tax`):**
   - `tax_gst_0_vet`: **0% GST** (Veterinary Healthcare Exempt)
   - `tax_gst_12_pharmacy`: **12% GST** (Veterinary Pharmacy)
   - `tax_gst_18_services`: **18% GST** (Grooming / Boarding / Packages)
   - Links `pet_id`, `pashumitra_bill_category`, and `wellness_subscription_id` on standard `account.move` invoices & vendor bills.
4. **Wellness Plans & Usage Counters (`pashumitra.wellness.plan`, `pashumitra.wellness.subscription`, `pashumitra.wellness.usage`):** Row-locked (`SELECT ... FOR UPDATE`) atomic session consumption preventing over-usage; automatic `exhausted` and daily-cron `expired` transitions; direct `account.move` invoice creation.
5. **Dashboards:** Extends Core `pashumitra.dashboard._get_integration_cards()` (*Low-Stock Medicines*, *Expiring Batches*) + standalone OWL 3 dashboard (`pashumitra_finance.dashboard`, `proxy` + `this.`).
6. **Customer Portal:** Extends `pashumitra_core.portal_pet_detail` via `#pet_portal_finance` + owner-scoped `/my/wellness` route (linking to standard Odoo `/my/invoices`).
7. **Security (`security/ir.access.csv`):** Multi-company restriction on every custom model; Portal read-only on own wellness plans & usage; Front Desk gets `stock.group_stock_user` + `account.group_account_invoice`; Manager gets `stock.group_stock_manager` + `account.group_account_manager`.
