# 🐾 PashuMitra – Pet Care & Veterinary Clinic Management System

**An Integrated Veterinary Clinic Management Platform built with Odoo 20.0** (JG University Odoo Hackathon — Ahmedabad, Gujarat).

PashuMitra is an all-in-one pet care and veterinary clinic management system designed to simplify clinic operations, improve pet healthcare management, and provide a seamless experience for veterinarians, clinic staff, and pet owners.

## Team Members
- **Aditya Goswami** — Member 1 (`pashumitra_core`: Core, CRM Enquiries, Pet Documents, Customer Portal, Security & Core Dashboard)
- **Maitra Patel** — Member 2 (`pashumitra_appointment`: Appointments, Grooming, Availability, Emergency Walk-ins, Reactive Pet Handling & Reminders)
- **Prit Patel** — Member 3 (`pashumitra_medical`: Medical Records, Prescriptions, Vaccinations, Weight History, Digital Health Card & Boarding)
- **Dhara** — Member 4 (`pashumitra_finance`: Inventory, Pharmacy, Batch/Expiry Tracking, Low-Stock Alerts, GST Billing & Wellness Plans)

---

## Project Overview

Veterinary clinics handle multiple operations such as pet registration, appointment scheduling, medical records, prescriptions, vaccinations, boarding, pharmacy inventory, and billing. Managing these operations separately leads to scheduling conflicts, missing records, and inefficient workflows.

PashuMitra brings all four pillars together into one integrated ERP platform powered by **Odoo 20.0**:

1. **Core Pet & Customer Management** (`pashumitra_core`)
2. **Appointment & Grooming Management** (`pashumitra_appointment`)
3. **Medical & Boarding Management** (`pashumitra_medical`)
4. **Pharmacy, Inventory & Finance Management** (`pashumitra_finance`)

---

## Key Features

### Pet & Customer Management (`pashumitra_core`)
- Pet owner management (`res.partner` extension with emergency contact & multi-pet smart button).
- Pet profiles (`pet.pet` with unique microchip index, age computation, allergies, temperament & reactive pet flag).
- Customer enquiries (`pashumitra.enquiry`) with deduplicated transactional conversion and `crm.lead` integration.
- Pet documents (`pet.document` using `BinaryValue`, expiry tracking & portal visibility opt-in).
- Customer portal foundation & editable owner profile (`/my/pashumitra/profile`).

### Appointment & Grooming (`pashumitra_appointment`)
- Veterinary & grooming appointment lifecycle (`APT/`) with `calendar.event` sync and strict transition validation.
- Consultation rooms, grooming bays & weekly staff availability.
- Concurrency-safe double-booking prevention (`pg_advisory_xact_lock` + post-lock overlap verification).
- Emergency walk-ins & reactive pet auto-reassignment to senior groomers.
- Timezone-aware (IST) appointment reminders with duplicate prevention.

### Medical & Boarding (`pashumitra_medical`)
- Medical records (`MED/`) with diagnosis, treatment, follow-up tracking & chatter.
- Prescriptions (`RX/`) with printable QWeb report.
- Vaccination records (`VAC/`) with daily reminder cron & overdue tracking.
- Weight history synced to `pet.pet.weight`.
- Digital Health Card (`/my/pets/<pet_id>/health-card`).
- Boarding stays (`BRD/`), kennel overlap locking, feeding/medication checklists & shared boarding photos.

### Pharmacy, Inventory & Finance (`pashumitra_finance`)
- Pharmacy metadata & dynamic low-stock alerts on `product.template`.
- Medicine batch & expiry tracking on `stock.lot` with daily expiry cron.
- Differentiated GST tax configurations (**0% Vet Healthcare Exempt**, **12% Pharmacy**, **18% Grooming/Boarding/Packages**).
- Pet-linked customer invoices (`account.move`).
- Wellness plans & subscriptions (`PLN/`) with atomic session counters and invoice creation.

### Dashboards & Portal
- OWL 3 interactive dashboards with live ORM metrics (Core dashboard auto-aggregates integration cards from installed modules).
- Owner-isolated customer portal with zero exposure of internal clinic/vet notes.

---

## Architecture & Module Dependencies

```text
                        pashumitra_core
                     /         |         \
                    v          v          v
    pashumitra_appointment  pashumitra_medical  pashumitra_finance
                     \         ^
                      \_______/  (medical integrates with appointment & product)
```

| Module | Path | Depends On | Key Models / Features |
| :--- | :--- | :--- | :--- |
| **`pashumitra_core`** | `addons/pashumitra_core` | `base`, `mail`, `contacts`, `portal`, `crm` | `res.partner`, `pet.pet`, `pet.document`, `pashumitra.enquiry`, `pashumitra.dashboard`, 5 clinic roles (`ir.access.csv`) |
| **`pashumitra_appointment`** | `addons/pashumitra_appointment` | `pashumitra_core`, `calendar` | `pashumitra.appointment`, `pashumitra.clinic.resource`, `pashumitra.grooming.service`, `pashumitra.staff.availability`, `pashumitra.appointment.reminder` |
| **`pashumitra_medical`** | `addons/pashumitra_medical` | `pashumitra_core`, `pashumitra_appointment`, `product` | `pet.medical.record`, `pet.prescription`, `pet.vaccination`, `pet.weight.history`, `pet.kennel`, `pet.boarding` |
| **`pashumitra_finance`** | `addons/pashumitra_finance` | `pashumitra_core`, `stock`, `account` | `product.template`, `stock.lot`, `account.move`, `pashumitra.wellness.plan`, `pashumitra.wellness.subscription`, `pashumitra.wellness.usage` |

---

## Prerequisites

- **Odoo:** `20.0` (source with `odoo-bin`)
- **Python:** `3.12+` (inside the Odoo virtual environment)
- **PostgreSQL:** `16+` (verified on PostgreSQL `17.12`)

---

## Quick Start (Windows PowerShell)

Replace placeholders (`<VENV_PYTHON>`, `<ODOO_BIN>`, `<ODOO_ADDONS_PATH>`, `<DB_USER>`, `<DB_PASSWORD>`, `<DB_PORT>`, `<DB_NAME>`) with your local environment values.

### 1. Clone the repository & switch to the integrated branch
```powershell
git clone https://github.com/Aaditya0411/Oddo_Hackathon_JG_University.git
cd Oddo_Hackathon_JG_University
git checkout feature/core-portal
```

### 2. Fresh Install (All 4 Modules)
```powershell
<VENV_PYTHON> <ODOO_BIN> `
  --db_user=<DB_USER> `
  --db_password=<DB_PASSWORD> `
  --db_host=127.0.0.1 `
  --db_port=<DB_PORT> `
  --addons-path=<ODOO_ADDONS_PATH>,.\addons `
  -d <DB_NAME> `
  -i pashumitra_core,pashumitra_appointment,pashumitra_medical,pashumitra_finance `
  --stop-after-init `
  --no-http
```

Example local dev setup (with PostgreSQL on port `4000`):
```powershell
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> `
  --db_password=<DB_PASSWORD> `
  --db_host=127.0.0.1 `
  --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_full_test `
  -i pashumitra_core,pashumitra_appointment,pashumitra_medical,pashumitra_finance `
  --stop-after-init `
  --no-http
```

### 3. Start the Odoo Server
```powershell
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> `
  --db_password=<DB_PASSWORD> `
  --db_host=127.0.0.1 `
  --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_full_test `
  --http-port=8069
```

Open in browser:
- **Backend / Dashboards:** `http://127.0.0.1:8069/odoo`
- **Login:** `http://127.0.0.1:8069/web/login?db=pashumitra_full_test`
- **Customer Portal:** `http://127.0.0.1:8069/my/pashumitra`

> Default login on a newly created database is usually `admin` / `admin` unless configured otherwise.

### 4. Upgrade Modules After Pulling Changes
```powershell
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> `
  --db_password=<DB_PASSWORD> `
  --db_host=127.0.0.1 `
  --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_full_test `
  -u pashumitra_core,pashumitra_appointment,pashumitra_medical,pashumitra_finance `
  --stop-after-init `
  --no-http
```

---

## Customer Portal Routes

| Route | Description |
| :--- | :--- |
| `/my/pashumitra` | Owner dashboard (welcome, pet count, cards, shared docs) |
| `/my/pets` | Owner's registered pets |
| `/my/pets/<pet_id>` | Pet profile + Appointments, Vaccinations, Boarding & Wellness sections |
| `/my/pets/<pet_id>/health-card` | Owner-scoped Digital Health Card |
| `/my/documents` | Shared pet documents (preview & download) |
| `/my/appointments` | Owner's veterinary & grooming appointments |
| `/my/wellness` | Owner's wellness plans & remaining sessions |
| `/my/pashumitra/profile` | Edit phone, address & emergency contact details |
| `/my/invoices` | Standard Odoo customer invoices |

---

## Roles & Security (Odoo 20.0 `ir.access`)

All modules use Odoo 20.0's unified `security/ir.access.csv` model and `res.groups.privilege` (`privilege_id`) with multi-company isolation and owner-scoped portal rules:

1. **Manager** — full CRUD across clinic, scheduling, medical, boarding, stock, and accounting records.
2. **Front Desk** — owners, pets, enquiries/CRM, appointments, boarding, wellness plans, invoicing & stock user.
3. **Veterinarian** — medical records, prescriptions, vaccinations, internal vet notes, appointments & boarding.
4. **Groomer** — read pet profiles & temperament, update own grooming appointments.
5. **Caretaker** — boarding stays, feeding/medication checklists, boarding photos & weight logs.
6. **Portal User** — read-only access strictly to own pets, shared documents, appointments, vaccinations, issued prescriptions, boarding stays, shared photos, wellness plans & invoices.

---

## Running Automated Tests

```powershell
C:\odoo-dev\venv\Scripts\python.exe C:\odoo-dev\odoo\odoo-bin `
  --db_user=<DB_USER> `
  --db_password=<DB_PASSWORD> `
  --db_host=127.0.0.1 `
  --db_port=4000 `
  --addons-path=C:\odoo-dev\odoo\addons,C:\odoo-dev\Oddo_Hackathon_JG_University\addons `
  -d pashumitra_full_test `
  -u pashumitra_medical,pashumitra_finance `
  --test-enable `
  --test-tags=/pashumitra_medical,/pashumitra_finance `
  --stop-after-init `
  --http-port=8077
```

---

## Module Documentation

- [Core Architecture (Member 1)](addons/pashumitra_core/docs/MEMBER1_CORE_ARCHITECTURE.md)
- [Core Integration Guide](addons/pashumitra_core/docs/INTEGRATION_GUIDE.md)
- [Appointment & Grooming Architecture (Member 2)](addons/pashumitra_appointment/docs/MEMBER2_APPOINTMENT_ARCHITECTURE.md)
- [Appointment Integration Guide](addons/pashumitra_appointment/docs/MEMBER2_INTEGRATION_GUIDE.md)
- [Medical & Boarding Architecture (Member 3)](addons/pashumitra_medical/docs/MEMBER3_MEDICAL_BOARDING_ARCHITECTURE.md)
- [Inventory, Pharmacy & Finance Architecture (Member 4)](addons/pashumitra_finance/docs/MEMBER4_FINANCE_ARCHITECTURE.md)
