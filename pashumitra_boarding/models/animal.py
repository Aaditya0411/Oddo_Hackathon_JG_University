from odoo import api, fields, models


class Animal(models.Model):
    _inherit = "animal"

    boarding_ids = fields.One2many("pet.boarding", "pet_id", string="Boarding Stays")
    boarding_count = fields.Integer(compute="_compute_boarding_count")

    @api.depends("boarding_ids")
    def _compute_boarding_count(self):
        for pet in self:
            pet.boarding_count = len(pet.boarding_ids)

    def action_view_boarding(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Boarding Stays",
            "res_model": "pet.boarding",
            "view_mode": "list,calendar,form",
            "domain": [("pet_id", "=", self.id)],
            "context": {"default_pet_id": self.id},
        }
