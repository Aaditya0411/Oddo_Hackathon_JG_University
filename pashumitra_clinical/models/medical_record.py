from odoo import api, fields, models


class PetMedicalRecord(models.Model):
    _name = "pet.medical.record"
    _description = "Veterinary Medical Record"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "visit_date desc, id desc"

    name = fields.Char(
        string="Record No.",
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
    doctor_id = fields.Many2one(
        "res.users",
        string="Veterinarian",
        required=True,
        default=lambda self: self.env.user,
        domain=lambda self: [
            ("groups_id", "in", self.env.ref("pet_care_management.group_doctor").ids)
        ],
        tracking=True,
    )
    visit_date = fields.Datetime(
        string="Visit Date",
        required=True,
        default=fields.Datetime.now,
    )
    weight = fields.Float(string="Weight (kg)")
    temperature_c = fields.Float(string="Temperature (°C)")
    heart_rate_bpm = fields.Integer(string="Heart Rate (bpm)")
    chief_complaint = fields.Char(string="Chief Complaint", required=True)
    symptoms = fields.Text(string="Symptoms / Observations")
    diagnosis = fields.Text(string="Diagnosis", tracking=True)
    treatment_plan = fields.Text(string="Treatment Plan")
    follow_up_date = fields.Date(string="Follow-Up Date")
    prescription_ids = fields.One2many(
        "pet.prescription",
        "medical_record_id",
        string="Prescriptions",
    )

    @api.onchange("pet_id")
    def _onchange_pet_id(self):
        if self.pet_id and self.pet_id.weight:
            self.weight = self.pet_id.weight

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = seq.next_by_code("pashumitra.medical.record") or "New"
        records = super().create(vals_list)
        for rec in records:
            if rec.weight:
                rec.pet_id.sudo().weight = rec.weight
        return records

    def action_create_prescription(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "New Prescription",
            "res_model": "pet.prescription",
            "view_mode": "form",
            "context": {
                "default_pet_id": self.pet_id.id,
                "default_medical_record_id": self.id,
                "default_doctor_id": self.doctor_id.id,
            },
        }
