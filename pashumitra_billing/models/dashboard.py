from datetime import timedelta

from odoo import api, fields, models


class PashuMitraDashboard(models.AbstractModel):
    _name = "pashumitra.dashboard"
    _description = "PashuMitra Live Clinic Dashboard Service"

    @api.model
    def get_dashboard_data(self):
        today = fields.Date.context_today(self)
        start_month = today.replace(day=1)
        start_today_dt = fields.Datetime.to_datetime(today)
        end_today_dt = start_today_dt + timedelta(days=1)
        reminder_days = self.env.company.vaccination_reminder_days or 30
        expiry_days = self.env.company.pharmacy_expiry_alert_days or 30
        expiry_threshold_dt = start_today_dt + timedelta(days=expiry_days)

        # Pets & Families
        family_count = self.env["res.partner"].sudo().search_count([("is_pet_family", "=", True)])
        pet_count = self.env["animal"].sudo().search_count([("active", "=", True)])

        # Today's Appointments
        appointments_today = self.env["resource.booking"].sudo().search(
            [
                ("start", ">=", start_today_dt),
                ("start", "<", end_today_dt),
                ("state", "!=", "canceled"),
            ]
        )
        appts_done = len(appointments_today.filtered(lambda a: a.outcome == "done"))

        # Boarding Kennels (12: 8 Dogs, 4 Cats)
        kennels = self.env["pet.kennel"].sudo().search([])
        dog_kennels = kennels.filtered(lambda k: k.species_type == "dog")
        cat_kennels = kennels.filtered(lambda k: k.species_type == "cat")
        dogs_occupied = len(dog_kennels.filtered(lambda k: k.state == "occupied"))
        cats_occupied = len(cat_kennels.filtered(lambda k: k.state == "occupied"))

        # Vaccinations Due Soon / Overdue
        vax_overdue = self.env["pet.vaccination"].sudo().search_count(
            [("next_due_date", "<", today)]
        )
        vax_due_soon = self.env["pet.vaccination"].sudo().search_count(
            [
                ("next_due_date", ">=", today),
                ("next_due_date", "<=", today + timedelta(days=reminder_days)),
            ]
        )

        # Pharmacy Alerts
        medicines = self.env["product.template"].sudo().search([("is_pet_medicine", "=", True)])
        low_stock_count = len(medicines.filtered(lambda p: p.qty_available <= p.min_stock_alert_qty))
        expiring_lots_count = self.env["stock.lot"].sudo().search_count(
            [
                ("product_id.is_pet_medicine", "=", True),
                ("expiration_date", "!=", False),
                ("expiration_date", "<=", expiry_threshold_dt),
            ]
        )

        # Active Wellness Plans
        active_plans = self.env["pet.wellness.plan"].sudo().search_count([("state", "=", "active")])

        # Revenue & Payments (Current Month, real database totals)
        invoices = self.env["account.move"].sudo().search(
            [
                ("move_type", "=", "out_invoice"),
                ("state", "=", "posted"),
                ("invoice_date", ">=", start_month),
            ]
        )
        monthly_revenue = sum(invoices.mapped("amount_total"))
        pending_receivable = sum(invoices.mapped("amount_residual"))

        payments = self.env["account.payment"].sudo().search(
            [
                ("payment_type", "=", "inbound"),
                ("state", "in", ("in_process", "paid")),
                ("date", ">=", start_month),
            ]
        )
        payment_breakdown = {"cash": 0.0, "card": 0.0, "upi": 0.0, "bank": 0.0}
        for pay in payments:
            ch = pay.payment_channel or "bank"
            payment_breakdown[ch] = payment_breakdown.get(ch, 0.0) + pay.amount

        # Recent upcoming appointments for quick table
        upcoming = self.env["resource.booking"].sudo().search(
            [("start", ">=", start_today_dt), ("state", "!=", "canceled")],
            order="start asc",
            limit=6,
        )
        upcoming_list = [
            {
                "id": a.id,
                "pet": a.pet_id.name or "",
                "owner": ", ".join(a.partner_ids.mapped("name")),
                "type": a.type_id.name or "Visit",
                "staff": a.combination_id.name or "Unassigned",
                "start": fields.Datetime.to_string(a.start) if a.start else "",
                "outcome": a.outcome or a.state,
            }
            for a in upcoming
        ]

        return {
            "currency_symbol": self.env.company.currency_id.symbol or "₹",
            "clinic_name": self.env.company.name,
            "clinic_tagline": self.env.company.clinic_tagline or "Veterinary Care, Grooming & Boarding",
            "families": family_count,
            "pets": pet_count,
            "appointments_today": len(appointments_today),
            "appointments_done": appts_done,
            "kennels_total": len(kennels),
            "kennels_occupied": dogs_occupied + cats_occupied,
            "dogs_total": len(dog_kennels),
            "dogs_occupied": dogs_occupied,
            "cats_total": len(cat_kennels),
            "cats_occupied": cats_occupied,
            "vax_overdue": vax_overdue,
            "vax_due_soon": vax_due_soon,
            "low_stock_count": low_stock_count,
            "expiring_lots_count": expiring_lots_count,
            "active_plans": active_plans,
            "monthly_revenue": monthly_revenue,
            "pending_receivable": pending_receivable,
            "payment_breakdown": payment_breakdown,
            "upcoming_appointments": upcoming_list,
        }
