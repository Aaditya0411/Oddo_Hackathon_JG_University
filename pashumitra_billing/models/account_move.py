from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    pet_id = fields.Many2one(
        "animal",
        string="Pet",
        index=True,
        ondelete="set null",
        help="Optional pet associated with this GST invoice.",
    )
    payment_channel = fields.Selection(
        [
            ("cash", "Cash"),
            ("card", "Card"),
            ("upi", "UPI"),
            ("bank", "Bank Transfer"),
        ],
        string="Preferred Payment Mode",
    )
    upi_reference = fields.Char(string="UPI Ref / UTR")
    clinic_gst_note = fields.Char(
        string="GST Summary Note",
        default="Veterinary care & pet services billed under Indian GST.",
    )
