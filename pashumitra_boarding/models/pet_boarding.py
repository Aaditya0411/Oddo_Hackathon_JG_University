import math

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class PetBoarding(models.Model):
    _name = "pet.boarding"
    _description = "Pet Boarding Stay"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "check_in desc, id desc"

    name = fields.Char(
        string="Reference",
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
        tracking=True,
    )
    owner_id = fields.Many2one(
        "res.partner",
        string="Pet Family",
        related="pet_id.owner_id",
        store=True,
        readonly=True,
    )
    pet_species_id = fields.Many2one(
        "animal.species",
        related="pet_id.species_id",
        string="Species",
        readonly=True,
    )
    kennel_id = fields.Many2one(
        "pet.kennel",
        string="Kennel",
        required=True,
        index=True,
        ondelete="restrict",
        tracking=True,
    )
    kennel_zone = fields.Selection(
        related="kennel_id.species_type",
        string="Zone",
        store=True,
        readonly=True,
    )
    check_in = fields.Datetime(
        string="Check-In",
        required=True,
        default=fields.Datetime.now,
        tracking=True,
    )
    check_out = fields.Datetime(
        string="Check-Out",
        required=True,
        tracking=True,
    )
    nights = fields.Integer(
        string="Nights",
        compute="_compute_nights_and_total",
        store=True,
    )
    daily_rate = fields.Float(
        string="Rate / Night (INR)",
        compute="_compute_daily_rate",
        store=True,
        readonly=False,
    )
    estimated_total = fields.Float(
        string="Total (INR)",
        compute="_compute_nights_and_total",
        store=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("reserved", "Reserved"),
            ("checked_in", "Checked In"),
            ("checked_out", "Checked Out"),
            ("invoiced", "Invoiced"),
            ("canceled", "Canceled"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True,
        index=True,
    )
    feeding_instructions = fields.Text(string="Feeding Instructions")
    medication_notes = fields.Text(string="Medication Schedule")
    emergency_contact = fields.Char(string="Emergency Contact")
    belongings = fields.Char(string="Items Left with Pet")
    daily_log_ids = fields.One2many(
        "pet.boarding.log",
        "boarding_id",
        string="Daily Care Logs",
    )
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Sales Order",
        readonly=True,
        copy=False,
    )

    @api.depends("kennel_id")
    def _compute_daily_rate(self):
        for stay in self:
            if stay.kennel_id:
                stay.daily_rate = stay.kennel_id.daily_rate
            elif not stay.daily_rate:
                stay.daily_rate = self.env.company.boarding_default_rate or 900.0

    @api.depends("check_in", "check_out", "daily_rate")
    def _compute_nights_and_total(self):
        for stay in self:
            if stay.check_in and stay.check_out and stay.check_out > stay.check_in:
                hours = (stay.check_out - stay.check_in).total_seconds() / 3600.0
                stay.nights = max(1, math.ceil(hours / 24.0))
            else:
                stay.nights = 0
            stay.estimated_total = stay.nights * (stay.daily_rate or 0.0)

    @api.onchange("pet_id")
    def _onchange_pet_id(self):
        if self.pet_id:
            self.feeding_instructions = self.pet_id.diet_notes or self.pet_id.feeding_schedule
            owner = self.pet_id.owner_id
            if owner.emergency_contact_phone:
                self.emergency_contact = (
                    f"{owner.emergency_contact_name or owner.name}: {owner.emergency_contact_phone}"
                )
            else:
                self.emergency_contact = owner.phone or ""

    @api.constrains("check_in", "check_out")
    def _check_dates(self):
        for stay in self:
            if stay.check_in and stay.check_out and stay.check_out <= stay.check_in:
                raise ValidationError(_("Check-out must be after check-in."))

    @api.constrains("pet_id", "kennel_id")
    def _check_species_matches_kennel(self):
        dog_species = self.env.ref("animal.dog", raise_if_not_found=False)
        cat_species = self.env.ref("animal.cat", raise_if_not_found=False)
        for stay in self:
            if not stay.pet_id or not stay.kennel_id:
                continue
            if dog_species and stay.pet_id.species_id == dog_species and stay.kennel_id.species_type != "dog":
                raise ValidationError(
                    _("Dogs can only be assigned to Dog Kennels (DOG-01 to DOG-08).")
                )
            if cat_species and stay.pet_id.species_id == cat_species and stay.kennel_id.species_type != "cat":
                raise ValidationError(
                    _("Cats can only be assigned to Cat Condos (CAT-01 to CAT-04).")
                )

    @api.constrains("kennel_id", "check_in", "check_out", "state")
    def _check_kennel_overlap(self):
        for stay in self:
            if stay.state in ("canceled", "checked_out", "invoiced"):
                continue
            if not (stay.kennel_id and stay.check_in and stay.check_out):
                continue
            conflict = self.search(
                [
                    ("id", "!=", stay.id),
                    ("kennel_id", "=", stay.kennel_id.id),
                    ("state", "in", ("draft", "reserved", "checked_in")),
                    ("check_in", "<", stay.check_out),
                    ("check_out", ">", stay.check_in),
                ],
                limit=1,
            )
            if conflict:
                raise ValidationError(
                    _(
                        "Kennel %(kennel)s is already booked by %(pet)s (%(ref)s) during that period.",
                        kennel=stay.kennel_id.name,
                        pet=conflict.pet_id.name,
                        ref=conflict.name,
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = seq.next_by_code("pashumitra.boarding") or "New"
        return super().create(vals_list)

    def action_reserve(self):
        self.write({"state": "reserved"})

    def action_check_in(self):
        for stay in self:
            if stay.kennel_id.state == "maintenance":
                raise UserError(_("Kennel %s is under maintenance.", stay.kennel_id.name))
            stay.state = "checked_in"
            stay.kennel_id.state = "occupied"

    def action_check_out(self):
        for stay in self:
            stay.state = "checked_out"
            stay.kennel_id.state = "cleaning"

    def action_cancel(self):
        for stay in self:
            was_in = stay.state == "checked_in"
            stay.state = "canceled"
            if was_in:
                stay.kennel_id.state = "cleaning"

    def action_create_sales_order(self):
        self.ensure_one()
        if self.sale_order_id:
            return {
                "type": "ir.actions.act_window",
                "res_model": "sale.order",
                "view_mode": "form",
                "res_id": self.sale_order_id.id,
            }
        product = self.env.ref("pashumitra_boarding.service_pet_boarding", raise_if_not_found=False)
        if not product:
            raise UserError(_("Pet Boarding service product is missing."))
        nights = max(1, self.nights)
        order = self.env["sale.order"].create(
            {
                "partner_id": self.owner_id.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "name": f"Pet Boarding: {self.pet_id.name} ({self.kennel_id.code}, {nights} night(s))",
                            "product_uom_qty": nights,
                            "price_unit": self.daily_rate or product.list_price,
                        }
                    )
                ],
            }
        )
        self.sale_order_id = order
        if self.state == "checked_out":
            self.state = "invoiced"
        return {
            "type": "ir.actions.act_window",
            "name": _("Sales Order"),
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": order.id,
        }

    @api.model
    def _cron_boarding_reminders(self):
        today = fields.Date.context_today(self)
        todo_type = self.env.ref("mail.mail_activity_data_todo")
        reception = self.env.ref("pet_care_management.group_receptionist", raise_if_not_found=False)
        target_user = (reception.users[:1] if reception else False) or self.env.user
        departures = self.search([("state", "=", "checked_in")])
        for stay in departures:
            if fields.Date.to_date(stay.check_out) == today:
                exists = self.env["mail.activity"].search_count(
                    [
                        ("res_model", "=", "pet.boarding"),
                        ("res_id", "=", stay.id),
                        ("summary", "ilike", "Check-out Today"),
                    ]
                )
                if not exists:
                    stay.activity_schedule(
                        activity_type_id=todo_type.id,
                        user_id=target_user.id,
                        summary=f"Check-out Today: {stay.pet_id.name} ({stay.kennel_id.code})",
                    )


class PetBoardingLog(models.Model):
    _name = "pet.boarding.log"
    _description = "Boarding Daily Care Log"
    _order = "log_time desc, id desc"

    boarding_id = fields.Many2one(
        "pet.boarding",
        required=True,
        ondelete="cascade",
        index=True,
    )
    log_time = fields.Datetime(
        string="Time",
        required=True,
        default=fields.Datetime.now,
    )
    activity_type = fields.Selection(
        [
            ("meal", "Meal / Feeding"),
            ("walk", "Walk / Exercise"),
            ("medication", "Medication Given"),
            ("play", "Playtime / Enrichment"),
            ("check", "Wellness Check"),
        ],
        required=True,
        default="meal",
    )
    mood = fields.Selection(
        [
            ("happy", "Happy & Active"),
            ("calm", "Calm & Relaxed"),
            ("shy", "Shy / Quiet"),
            ("unwell", "Needs Vet Attention"),
        ],
        default="happy",
    )
    notes = fields.Char(string="Care Notes", required=True)
    staff_id = fields.Many2one(
        "res.users",
        string="Recorded By",
        default=lambda self: self.env.user,
        readonly=True,
    )
