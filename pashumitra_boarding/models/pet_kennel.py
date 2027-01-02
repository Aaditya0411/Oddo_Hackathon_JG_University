from odoo import api, fields, models


class PetKennel(models.Model):
    _name = "pet.kennel"
    _description = "Boarding Kennel"
    _order = "species_type, code"

    code = fields.Char(string="Kennel Code", required=True, index=True)
    name = fields.Char(string="Kennel Name", required=True)
    species_type = fields.Selection(
        [
            ("dog", "Dog Kennel"),
            ("cat", "Cat Condo"),
        ],
        string="Zone / Species",
        required=True,
        default="dog",
        index=True,
    )
    size = fields.Selection(
        [
            ("small", "Small"),
            ("medium", "Medium"),
            ("large", "Large"),
            ("suite", "Suite"),
        ],
        string="Size",
        default="medium",
    )
    daily_rate = fields.Float(
        string="Rate per Night (INR)",
        default=lambda self: self.env.company.boarding_default_rate or 900.0,
        required=True,
    )
    state = fields.Selection(
        [
            ("available", "Available"),
            ("occupied", "Occupied"),
            ("cleaning", "Cleaning"),
            ("maintenance", "Maintenance"),
        ],
        string="Status",
        default="available",
        required=True,
        index=True,
    )
    amenities = fields.Char(string="Amenities")
    notes = fields.Text(string="Notes")
    active = fields.Boolean(default=True)
    boarding_ids = fields.One2many("pet.boarding", "kennel_id", string="Boarding Stays")
    current_boarding_id = fields.Many2one(
        "pet.boarding",
        string="Current Guest",
        compute="_compute_current_boarding",
    )
    current_pet_id = fields.Many2one(
        "animal",
        string="Current Pet",
        related="current_boarding_id.pet_id",
    )

    _sql_constraints = [
        ("kennel_code_unique", "unique(code)", "Kennel code must be unique."),
    ]

    @api.depends("boarding_ids.state")
    def _compute_current_boarding(self):
        for kennel in self:
            active_stay = kennel.boarding_ids.filtered(lambda b: b.state == "checked_in")[:1]
            kennel.current_boarding_id = active_stay

    def action_mark_available(self):
        self.write({"state": "available"})

    def action_mark_cleaning(self):
        self.write({"state": "cleaning"})

    def action_mark_maintenance(self):
        self.write({"state": "maintenance"})
