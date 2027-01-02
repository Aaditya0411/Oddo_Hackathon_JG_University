from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class PetPrescription(models.Model):
    _name = "pet.prescription"
    _description = "Veterinary Prescription"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"

    name = fields.Char(
        string="Rx Number",
        readonly=True,
        copy=False,
        default="New",
        index=True,
    )
    pet_id = fields.Many2one(
        "animal",
        string="Pet",
        required=True,
        index=True,
        ondelete="restrict",
    )
    owner_id = fields.Many2one(
        "res.partner",
        related="pet_id.owner_id",
        string="Pet Family",
        store=True,
        readonly=True,
    )
    medical_record_id = fields.Many2one(
        "pet.medical.record",
        string="Medical Record",
        ondelete="set null",
    )
    doctor_id = fields.Many2one(
        "res.users",
        string="Prescribed By",
        required=True,
        default=lambda self: self.env.user,
        domain=lambda self: [
            ("groups_id", "in", self.env.ref("pet_care_management.group_doctor").ids)
        ],
    )
    date = fields.Date(
        string="Date",
        required=True,
        default=fields.Date.context_today,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("issued", "Issued"),
            ("dispensed", "Dispensed"),
            ("canceled", "Canceled"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True,
        index=True,
    )
    notes = fields.Text(string="General Advice / Notes")
    line_ids = fields.One2many(
        "pet.prescription.line",
        "prescription_id",
        string="Medications",
    )
    picking_id = fields.Many2one(
        "stock.picking",
        string="Pharmacy Issue",
        readonly=True,
        copy=False,
    )
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Sales Order",
        readonly=True,
        copy=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = seq.next_by_code("pashumitra.prescription") or "New"
        return super().create(vals_list)

    def action_issue(self):
        for rx in self:
            if not rx.line_ids:
                raise UserError(_("Add at least one medication before issuing the prescription."))
            rx.state = "issued"

    def action_cancel(self):
        self.write({"state": "canceled"})

    def action_dispense(self):
        self.ensure_one()
        if self.state != "issued":
            raise UserError(_("Only issued prescriptions can be dispensed."))
        if not self.line_ids:
            raise UserError(_("Add medications to dispense."))
        picking_type = self.env["stock.picking.type"].sudo().search(
            [("code", "=", "outgoing"), ("company_id", "=", self.env.company.id)],
            limit=1,
        )
        if not picking_type:
            picking_type = self.env["stock.picking.type"].sudo().search(
                [("code", "=", "outgoing")], limit=1
            )
        if not picking_type:
            raise UserError(_("No outgoing stock operation type found for dispensing."))
        customer_loc = self.env.ref("stock.stock_location_customers")
        picking = self.env["stock.picking"].sudo().create(
            {
                "partner_id": self.owner_id.id,
                "picking_type_id": picking_type.id,
                "location_id": picking_type.default_location_src_id.id,
                "location_dest_id": customer_loc.id,
                "origin": self.name,
                "move_ids": [
                    Command.create(
                        {
                            "name": line.product_id.display_name,
                            "product_id": line.product_id.id,
                            "product_uom_qty": line.quantity,
                            "product_uom": line.product_id.uom_id.id,
                            "location_id": picking_type.default_location_src_id.id,
                            "location_dest_id": customer_loc.id,
                        }
                    )
                    for line in self.line_ids
                ],
            }
        )
        picking.action_confirm()
        self.write({"picking_id": picking.id, "state": "dispensed"})
        return {
            "type": "ir.actions.act_window",
            "name": _("Pharmacy Dispense"),
            "res_model": "stock.picking",
            "view_mode": "form",
            "res_id": picking.id,
        }

    def action_create_sales_order(self):
        self.ensure_one()
        if self.sale_order_id:
            return {
                "type": "ir.actions.act_window",
                "res_model": "sale.order",
                "view_mode": "form",
                "res_id": self.sale_order_id.id,
            }
        if not self.line_ids:
            raise UserError(_("No medications to bill."))
        order = self.env["sale.order"].create(
            {
                "partner_id": self.owner_id.id,
                "origin": self.name,
                "order_line": [
                    Command.create(
                        {
                            "product_id": line.product_id.id,
                            "product_uom_qty": line.quantity,
                            "name": f"{line.product_id.display_name} ({line.dosage or ''} {line.frequency or ''})".strip(),
                        }
                    )
                    for line in self.line_ids
                ],
            }
        )
        self.sale_order_id = order
        return {
            "type": "ir.actions.act_window",
            "name": _("Sales Order"),
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": order.id,
        }


class PetPrescriptionLine(models.Model):
    _name = "pet.prescription.line"
    _description = "Prescription Medication Line"
    _order = "id"

    prescription_id = fields.Many2one(
        "pet.prescription",
        required=True,
        ondelete="cascade",
        index=True,
    )
    product_id = fields.Many2one(
        "product.product",
        string="Medicine",
        required=True,
        domain=[("is_pet_medicine", "=", True)],
        ondelete="restrict",
    )
    dosage = fields.Char(string="Dosage")
    frequency = fields.Selection(
        [
            ("od", "Once Daily (OD)"),
            ("bd", "Twice Daily (BD)"),
            ("tds", "Three Times Daily (TDS)"),
            ("sos", "As Needed (SOS)"),
            ("stat", "Single Dose (STAT)"),
        ],
        string="Frequency",
        default="bd",
        required=True,
    )
    duration_days = fields.Integer(string="Days", default=5)
    route = fields.Selection(
        [
            ("oral", "Oral"),
            ("topical", "Topical / Drops"),
            ("injection", "Injection"),
        ],
        string="Route",
        default="oral",
    )
    quantity = fields.Float(string="Qty", default=1.0, required=True)
    instructions = fields.Char(string="Instructions")

    @api.constrains("quantity")
    def _check_quantity(self):
        if any(line.quantity <= 0 for line in self):
            raise ValidationError(_("Quantity must be greater than zero."))
