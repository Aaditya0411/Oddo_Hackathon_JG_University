from datetime import timedelta

from odoo import api, fields, models


class PetVaccination(models.Model):
    _inherit = "pet.vaccination"

    batch_number = fields.Char(string="Batch / Lot No.")
    expiry_date = fields.Date(string="Vaccine Expiry")
    dose_notes = fields.Char(string="Dose / Route Notes")
    due_status = fields.Selection(
        [
            ("up_to_date", "Up to Date"),
            ("due_soon", "Due Soon"),
            ("overdue", "Overdue"),
        ],
        string="Status",
        compute="_compute_due_status",
        search="_search_due_status",
    )

    @api.depends("next_due_date")
    def _compute_due_status(self):
        today = fields.Date.context_today(self)
        reminder_days = self.env.company.vaccination_reminder_days or 30
        soon = today + timedelta(days=reminder_days)
        for vax in self:
            if not vax.next_due_date:
                vax.due_status = "up_to_date"
            elif vax.next_due_date < today:
                vax.due_status = "overdue"
            elif vax.next_due_date <= soon:
                vax.due_status = "due_soon"
            else:
                vax.due_status = "up_to_date"

    def _search_due_status(self, operator, value):
        today = fields.Date.context_today(self)
        reminder_days = self.env.company.vaccination_reminder_days or 30
        soon = today + timedelta(days=reminder_days)
        if value == "overdue" and operator == "=":
            return [("next_due_date", "<", today)]
        if value == "due_soon" and operator == "=":
            return [("next_due_date", ">=", today), ("next_due_date", "<=", soon)]
        return [("next_due_date", ">", soon)]
