from odoo import _, api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_pet_medicine = fields.Boolean(
        string="Veterinary Medicine",
        default=False,
        index=True,
    )
    medicine_category = fields.Selection(
        [
            ("antibiotic", "Antibiotic"),
            ("vaccine", "Vaccine"),
            ("parasiticide", "Dewormer / Parasiticide"),
            ("anti_inflammatory", "Pain / Anti-inflammatory"),
            ("supplement", "Supplement / Vitamin"),
            ("topical", "Shampoo / Topical Care"),
            ("surgical", "Surgical / Consumable"),
        ],
        string="Medicine Category",
    )
    requires_prescription = fields.Boolean(
        string="Requires Prescription",
        default=False,
    )
    dosage_form = fields.Selection(
        [
            ("tablet", "Tablet / Chewable"),
            ("syrup", "Syrup / Suspension"),
            ("injection", "Injection / Vial"),
            ("drops", "Ear / Eye Drops"),
            ("cream", "Cream / Ointment"),
            ("spray", "Spray / Spot-on"),
            ("shampoo", "Medicated Shampoo"),
        ],
        string="Dosage Form",
    )
    active_ingredient = fields.Char(string="Active Ingredient / Salt")
    storage_instructions = fields.Char(
        string="Storage Instructions",
        default="Store in a cool, dry place below 25°C",
    )
    min_stock_alert_qty = fields.Float(
        string="Low-Stock Alert Threshold",
        default=10.0,
        help="Trigger an alert when available stock drops to or below this quantity.",
    )
    is_low_stock = fields.Boolean(
        string="Low Stock",
        compute="_compute_is_low_stock",
        search="_search_is_low_stock",
    )

    @api.depends("qty_available", "min_stock_alert_qty", "is_pet_medicine")
    def _compute_is_low_stock(self):
        for product in self:
            product.is_low_stock = (
                product.is_pet_medicine
                and product.qty_available <= product.min_stock_alert_qty
            )

    def _search_is_low_stock(self, operator, value):
        medicines = self.search([("is_pet_medicine", "=", True)])
        low_ids = medicines.filtered(
            lambda p: p.qty_available <= p.min_stock_alert_qty
        ).ids
        if (operator == "=" and value) or (operator == "!=" and not value):
            return [("id", "in", low_ids)]
        return [("id", "not in", low_ids)]

    def action_open_reorder_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Create Reorder Purchase Order"),
            "res_model": "pashumitra.pharmacy.reorder.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_product_tmpl_id": self.id,
                "default_quantity": max(self.min_stock_alert_qty * 2 - self.qty_available, 10.0),
            },
        }
