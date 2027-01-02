from odoo import fields, models


class AccountPayment(models.Model):
    _inherit = "account.payment"

    payment_channel = fields.Selection(
        [
            ("cash", "Cash"),
            ("card", "Card"),
            ("upi", "UPI"),
            ("bank", "Bank Transfer"),
        ],
        string="Payment Mode",
        default="upi",
    )
    upi_reference = fields.Char(string="UPI Ref / UTR No.")
    card_last4 = fields.Char(string="Card Last 4 Digits", size=4)


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    payment_channel = fields.Selection(
        [
            ("cash", "Cash"),
            ("card", "Card"),
            ("upi", "UPI"),
            ("bank", "Bank Transfer"),
        ],
        string="Payment Mode",
        default="upi",
    )
    upi_reference = fields.Char(string="UPI Ref / UTR No.")
    card_last4 = fields.Char(string="Card Last 4 Digits", size=4)

    def _create_payment_vals_from_wizard(self, batch_result):
        vals = super()._create_payment_vals_from_wizard(batch_result)
        vals.update(
            {
                "payment_channel": self.payment_channel,
                "upi_reference": self.upi_reference,
                "card_last4": self.card_last4,
            }
        )
        return vals

    def _create_payment_vals_from_batch(self, batch_result):
        vals = super()._create_payment_vals_from_batch(batch_result)
        vals.update(
            {
                "payment_channel": self.payment_channel,
                "upi_reference": self.upi_reference,
                "card_last4": self.card_last4,
            }
        )
        return vals
