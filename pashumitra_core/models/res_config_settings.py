from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    clinic_tagline = fields.Char(
        related="company_id.clinic_tagline",
        readonly=False,
    )
    clinic_registration_no = fields.Char(
        related="company_id.clinic_registration_no",
        readonly=False,
    )
    clinic_emergency_phone = fields.Char(
        related="company_id.clinic_emergency_phone",
        readonly=False,
    )
    clinic_working_hours = fields.Char(
        related="company_id.clinic_working_hours",
        readonly=False,
    )
    pharmacy_expiry_alert_days = fields.Integer(
        related="company_id.pharmacy_expiry_alert_days",
        readonly=False,
    )
    boarding_default_rate = fields.Float(
        related="company_id.boarding_default_rate",
        readonly=False,
    )
