# 🐾 PashuMitra – Pet Care & Veterinary Clinic Management System

**An Integrated Veterinary Clinic Management Platform built with Odoo 20.0**

PashuMitra is an all-in-one pet care and veterinary clinic management system designed to simplify clinic operations, improve pet healthcare management, and provide a seamless experience for veterinarians, clinic staff, and pet owners.

---

## 🚀 Project Overview

Veterinary clinics handle multiple operations such as pet registration, appointment scheduling, medical records, prescriptions, vaccinations, boarding, pharmacy inventory, and billing.

Managing these operations separately can lead to errors, scheduling conflicts, missing records, and inefficient workflows.

PashuMitra solves this problem by bringing all these operations together into one integrated ERP platform powered by Odoo 20.

## 🎯 Problem Statement

- Manual appointment scheduling and booking conflicts.
- Disorganized pet medical records.
- Difficulty tracking vaccinations and prescriptions.
- Inefficient kennel and boarding management.
- Medicine stock and expiry management challenges.
- Complex billing and GST calculations.
- Limited access to pet healthcare information for owners.

## 💡 Our Solution

PashuMitra provides a centralized platform connecting four major business modules:

1. Core Pet & Customer Management
2. Appointment & Grooming Management
3. Medical & Boarding Management
4. Pharmacy, Inventory & Finance Management

---

## ✨ Key Features

### 🐕 Pet & Customer Management
- Pet registration and profile management.
- Owner and customer management.
- CRM enquiries.
- Pet document management.
- Customer portal.

### 📅 Appointment & Grooming
- Appointment scheduling and lifecycle management.
- Staff availability management.
- Double-booking prevention.
- Emergency walk-in appointments.
- Grooming services and workflows.
- Automated appointment reminders.
- Customer appointment portal.

### 🩺 Medical & Boarding
- Digital medical records.
- Diagnosis and treatment tracking.
- Prescription management.
- Vaccination records and reminders.
- Pet weight history.
- Digital health cards.
- Boarding management.
- Kennel allocation.
- Feeding and medication checklists.
- Boarding photo management.

### 💊 Pharmacy & Finance
- Pharmacy product management.
- Low-stock alerts.
- Medicine batch and expiry tracking.
- Automated expiry notifications.
- GST configurations: 0%, 12%, and 18%.
- Pet-linked invoices.
- Wellness plans and subscriptions.
- Atomic session usage management.
- Odoo Accounting integration.

### 📊 Dashboard & Portal
- OWL 3 dashboards.
- Integrated clinic dashboard.
- Appointment and emergency statistics.
- Medical and vaccination monitoring.
- Pharmacy and inventory monitoring.
- Customer portal with owner-level access restrictions.

---

## 🧩 Project Modules

| Module | Technical Name | Description |
|---|---|---|
| Core Management | `pashumitra_core` | Pet profiles, owners, CRM and documents |
| Appointment Management | `pashumitra_appointment` | Appointments, grooming and staff scheduling |
| Medical & Boarding | `pashumitra_medical` | Medical records, prescriptions, vaccinations and boarding |
| Finance & Inventory | `pashumitra_finance` | Pharmacy, inventory, GST, invoices and wellness plans |

### Module Architecture

```text
                 PASHUMITRA PLATFORM
                         |
                         v
                   CORE MODULE
                         |
              +----------+----------+
              |                     |
              v                     v
        APPOINTMENT              MEDICAL
         MODULE                  MODULE
              |                     |
              +----------+----------+
                         |
                         v
                 FINANCE MODULE
                         |
                         v
                    POSTGRESQL
