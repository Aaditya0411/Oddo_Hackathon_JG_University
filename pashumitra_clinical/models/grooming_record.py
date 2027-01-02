from odoo import fields, models


class PetGroomingRecord(models.Model):
    _name = "pet.grooming.record"
    _description = "Pet Grooming Record"
    _inherit = ["mail.thread"]
    _order = "date desc, id desc"

    name = fields.Char(string="Summary", required=True, default="Grooming Session")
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
    appointment_id = fields.Many2one(
        "resource.booking",
        string="Appointment",
        ondelete="set null",
    )
    groomer_id = fields.Many2one(
        "res.users",
        string="Groomer",
        required=True,
        default=lambda self: self.env.user,
        domain=lambda self: [
            ("groups_id", "in", self.env.ref("pet_care_management.group_groomer").ids)
        ],
    )
    date = fields.Datetime(string="Date", required=True, default=fields.Datetime.now)
    coat_condition = fields.Selection(
        [
            ("good", "Clean & Healthy"),
            ("mild_mats", "Mild Matting"),
            ("heavy_mats", "Heavy Matting"),
            ("shedding", "Heavy Shedding"),
            ("sensitive", "Sensitive / Irritated Skin"),
        ],
        string="Coat Condition",
        default="good",
    )
    bath_shampoo = fields.Char(string="Shampoo / Product Used")
    include_bath = fields.Boolean(string="Bath & Blow Dry", default=True)
    include_haircut = fields.Boolean(string="Full Haircut / Styling", default=True)
    include_nail_trim = fields.Boolean(string="Nail Trim", default=True)
    include_ear_clean = fields.Boolean(string="Ear Cleaning", default=True)
    include_sanitary_trim = fields.Boolean(string="Sanitary & Paw Pad Trim", default=True)
    style_notes = fields.Text(string="Coat & Style Notes")
    before_image = fields.Image(string="Before Photo", max_width=1024, max_height=1024)
    after_image = fields.Image(string="After Photo", max_width=1024, max_height=1024)
    next_grooming_date = fields.Date(string="Recommended Next Grooming")
