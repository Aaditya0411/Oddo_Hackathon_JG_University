from dateutil.relativedelta import relativedelta

from odoo import Command, _, api, fields, models


class PetWellnessPlan(models.Model):
    _name = "pet.wellness.plan"
    _description = "Pet Wellness & Starter Plan"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "start_date desc, id desc"

    name = fields.Char(
        string="Plan Reference",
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
    plan_type = fields.Selection(
        [
            ("puppy_starter", "Puppy Starter Pack (₹4,500)"),
            ("annual_wellness", "Annual Wellness Plan (₹8,000/yr)"),
        ],
        string="Plan Type",
        required=True,
        default="annual_wellness",
        tracking=True,
    )
    price = fields.Float(
        string="Plan Price (INR)",
        compute="_compute_plan_defaults",
        store=True,
        readonly=False,
    )
    start_date = fields.Date(
        string="Start Date",
        required=True,
        default=fields.Date.context_today,
    )
    end_date = fields.Date(
        string="Valid Until",
        compute="_compute_end_date",
        store=True,
        readonly=False,
    )
    included_visits = fields.Integer(
        string="Included Vet Visits",
        compute="_compute_plan_defaults",
        store=True,
        readonly=False,
    )
    used_visits = fields.Integer(string="Visits Used", default=0)
    included_vaccines = fields.Integer(
        string="Included Vaccinations",
        compute="_compute_plan_defaults",
        store=True,
        readonly=False,
    )
    used_vaccines = fields.Integer(string="Vaccinations Used", default=0)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("active", "Active"),
            ("expired", "Expired"),
            ("canceled", "Canceled"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True,
    )
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Sales Order",
        readonly=True,
        copy=False,
    )
    notes = fields.Text(string="Plan Benefits / Notes")

    @api.depends("plan_type")
    def _compute_plan_defaults(self):
        for plan in self:
            if plan.plan_type == "puppy_starter":
                plan.price = 4500.0
                plan.included_visits = 2
                plan.included_vaccines = 3
            else:
                plan.price = 8000.0
                plan.included_visits = 6
                plan.included_vaccines = 2

    @api.depends("start_date", "plan_type")
    def _compute_end_date(self):
        for plan in self:
            if not plan.start_date:
                plan.end_date = False
            elif plan.plan_type == "puppy_starter":
                plan.end_date = plan.start_date + relativedelta(months=6)
            else:
                plan.end_date = plan.start_date + relativedelta(years=1)

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = seq.next_by_code("pashumitra.wellness.plan") or "New"
        return super().create(vals_list)

    def action_activate(self):
        self.write({"state": "active"})

    def action_cancel(self):
        self.write({"state": "canceled"})

    def action_create_sales_order(self):
        self.ensure_one()
        if self.sale_order_id:
            return {
                "type": "ir.actions.act_window",
                "res_model": "sale.order",
                "view_mode": "form",
                "res_id": self.sale_order_id.id,
            }
        xml_id = (
            "pashumitra_clinical.service_puppy_starter_pack"
            if self.plan_type == "puppy_starter"
            else "pashumitra_clinical.service_annual_wellness_plan"
        )
        product = self.env.ref(xml_id)
        order = self.env["sale.order"].create(
            {
                "partner_id": self.owner_id.id,
                "origin": self.name,
                "order_line": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "name": f"{product.name} — {self.pet_id.name}",
                            "product_uom_qty": 1.0,
                            "price_unit": self.price or product.list_price,
                        }
                    )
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
