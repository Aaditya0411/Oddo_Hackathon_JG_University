from odoo import fields, models


class ResourceBooking(models.Model):
    _inherit = "resource.booking"

    def action_new_medical_record(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Medical Consultation",
            "res_model": "pet.medical.record",
            "view_mode": "form",
            "context": {
                "default_pet_id": self.pet_id.id,
                "default_appointment_id": self.id,
                "default_chief_complaint": self.type_id.name or "Consultation",
            },
        }

    def action_new_grooming_record(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Grooming Record",
            "res_model": "pet.grooming.record",
            "view_mode": "form",
            "context": {
                "default_pet_id": self.pet_id.id,
                "default_appointment_id": self.id,
                "default_name": f"{self.pet_id.name} — {self.type_id.name or 'Grooming'}",
            },
        }
