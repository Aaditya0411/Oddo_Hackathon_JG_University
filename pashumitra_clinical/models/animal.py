from odoo import api, fields, models


class Animal(models.Model):
    _inherit = "animal"

    medical_record_ids = fields.One2many(
        "pet.medical.record",
        "pet_id",
        string="Medical History",
        groups="pet_care_management.group_doctor,pet_care_management.group_manager",
    )
    medical_record_count = fields.Integer(
        compute="_compute_clinical_counts",
        groups="pet_care_management.group_doctor,pet_care_management.group_manager",
    )
    prescription_ids = fields.One2many(
        "pet.prescription",
        "pet_id",
        string="Prescriptions",
        groups="pet_care_management.group_doctor,pet_care_management.group_receptionist",
    )
    prescription_count = fields.Integer(
        compute="_compute_clinical_counts",
        groups="pet_care_management.group_doctor,pet_care_management.group_receptionist",
    )
    grooming_record_ids = fields.One2many(
        "pet.grooming.record",
        "pet_id",
        string="Grooming History",
    )
    grooming_count = fields.Integer(compute="_compute_clinical_counts")
    wellness_plan_ids = fields.One2many(
        "pet.wellness.plan",
        "pet_id",
        string="Wellness Plans",
    )
    wellness_plan_count = fields.Integer(compute="_compute_clinical_counts")

    @api.depends("grooming_record_ids", "wellness_plan_ids")
    def _compute_clinical_counts(self):
        for pet in self:
            pet.grooming_count = len(pet.grooming_record_ids)
            pet.wellness_plan_count = len(pet.wellness_plan_ids)
            if self.env.user.has_group("pet_care_management.group_doctor") or self.env.user.has_group(
                "pet_care_management.group_manager"
            ):
                pet.medical_record_count = len(pet.medical_record_ids)
            else:
                pet.medical_record_count = 0
            if self.env.user.has_group("pet_care_management.group_doctor") or self.env.user.has_group(
                "pet_care_management.group_receptionist"
            ):
                pet.prescription_count = len(pet.prescription_ids)
            else:
                pet.prescription_count = 0

    def action_view_medical_records(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Medical History",
            "res_model": "pet.medical.record",
            "view_mode": "list,form",
            "domain": [("pet_id", "=", self.id)],
            "context": {"default_pet_id": self.id},
        }

    def action_view_prescriptions(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Prescriptions",
            "res_model": "pet.prescription",
            "view_mode": "list,form",
            "domain": [("pet_id", "=", self.id)],
            "context": {"default_pet_id": self.id},
        }

    def action_view_grooming_records(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Grooming History",
            "res_model": "pet.grooming.record",
            "view_mode": "list,form",
            "domain": [("pet_id", "=", self.id)],
            "context": {"default_pet_id": self.id},
        }

    def action_view_wellness_plans(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Wellness Plans",
            "res_model": "pet.wellness.plan",
            "view_mode": "list,form",
            "domain": [("pet_id", "=", self.id)],
            "context": {"default_pet_id": self.id},
        }
