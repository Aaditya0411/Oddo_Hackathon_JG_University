from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PharmacyReorderWizard(models.TransientModel):
    _name = "pashumitra.pharmacy.reorder.wizard"
    _description = "Quick Pharmacy Reorder Wizard"

    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Medicine",
        required=True,
        domain=[("is_pet_medicine", "=", True)],
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Supplier",
        required=True,
    )
    quantity = fields.Float(string="Order Quantity", required=True, default=20.0)
    unit_price = fields.Float(string="Estimated Unit Cost")

    @api.onchange("product_tmpl_id")
    def _onchange_product_tmpl_id(self):
        if self.product_tmpl_id:
            self.unit_price = self.product_tmpl_id.standard_price
            seller = self.product_tmpl_id.seller_ids[:1]
            if seller:
                self.partner_id = seller.partner_id
                self.unit_price = seller.price or self.unit_price

    def action_create_po(self):
        self.ensure_one()
        if self.quantity <= 0:
            raise UserError(_("Order quantity must be greater than zero."))
        variant = self.product_tmpl_id.product_variant_id
        po = self.env["purchase.order"].create(
            {
                "partner_id": self.partner_id.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": variant.id,
                            "product_qty": self.quantity,
                            "price_unit": self.unit_price or variant.standard_price,
                        },
                    )
                ],
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Purchase Order"),
            "res_model": "purchase.order",
            "view_mode": "form",
            "res_id": po.id,
        }
