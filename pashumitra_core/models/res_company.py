from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    clinic_tagline = fields.Char(
        string="Clinic Tagline",
        default="Compassionate Veterinary Care, Grooming & Boarding",
    )
    clinic_registration_no = fields.Char(
        string="Veterinary Clinic Registration No.",
    )
    clinic_gstin = fields.Char(
        string="Clinic GSTIN",
        help="Optional override if tax ID is displayed separately on clinic reports.",
    )
    clinic_emergency_phone = fields.Char(string="24x7 Emergency Phone")
    clinic_working_hours = fields.Char(
        string="Displayed Working Hours",
        default="Mon–Sat: 9:00 AM – 7:00 PM | Boarding: 24x7",
    )
    pharmacy_expiry_alert_days = fields.Integer(
        string="Medicine Expiry Alert (Days)",
        default=30,
        help="Alert clinic managers when medicine batches expire within this many days.",
    )
    boarding_default_rate = fields.Float(
        string="Default Boarding Rate (per night)",
        default=900.0,
    )
