from odoo import api, fields, models


class Animal(models.Model):
    _inherit = "animal"

    pet_code = fields.Char(
        string="Pet ID",
        readonly=True,
        copy=False,
        index=True,
    )
    temperament = fields.Selection(
        [
            ("calm", "Calm & Friendly"),
            ("shy", "Shy / Nervous"),
            ("energetic", "Energetic / Playful"),
            ("caution", "Handle with Care"),
            ("senior", "Senior / Gentle"),
        ],
        string="Temperament",
        default="calm",
    )
    diet_notes = fields.Text(
        string="Diet & Food Preferences",
        help="Regular diet, treats allowed, or feeding restrictions.",
    )
    feeding_schedule = fields.Char(
        string="Feeding Schedule",
        help="e.g. 2 meals/day — 8:00 AM and 7:00 PM",
    )
    care_alert = fields.Char(
        string="Clinic Alert Banner",
        help="Short warning displayed prominently on the pet card (e.g., 'Allergic to penicillin' or 'Needs muzzle').",
    )
    is_boarded_friendly = fields.Boolean(
        string="Suitable for Boarding",
        default=True,
    )
    owner_phone = fields.Char(
        related="owner_id.phone",
        string="Owner Phone",
        readonly=True,
    )
    owner_family_code = fields.Char(
        related="owner_id.family_code",
        string="Family ID",
        readonly=True,
    )
    appointment_count = fields.Integer(
        string="Appointments",
        compute="_compute_appointment_count",
        groups="resource_booking.group_user",
    )

    @api.depends("appointment_ids")
    def _compute_appointment_count(self):
        for pet in self:
            pet.appointment_count = len(pet.appointment_ids)

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if not vals.get("pet_code"):
                vals["pet_code"] = seq.next_by_code("pashumitra.pet")
        return super().create(vals_list)

    def action_view_appointments(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Appointments",
            "res_model": "resource.booking",
            "view_mode": "list,calendar,form",
            "domain": [("pet_id", "=", self.id)],
            "context": {"default_pet_id": self.id},
        }
