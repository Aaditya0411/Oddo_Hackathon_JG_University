from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_pet_family = fields.Boolean(
        string="Pet Family",
        default=False,
        help="Mark this contact as a registered PashuMitra pet family or owner.",
    )
    family_code = fields.Char(
        string="Family ID",
        readonly=True,
        copy=False,
        index=True,
    )
    family_head_id = fields.Many2one(
        "res.partner",
        string="Primary Family Account",
        domain="[('is_company', '=', False), ('id', '!=', id)]",
        help="Link secondary family members to the primary household account.",
    )
    family_member_ids = fields.One2many(
        "res.partner",
        "family_head_id",
        string="Family Members",
    )
    family_member_count = fields.Integer(
        string="Family Members",
        compute="_compute_family_member_count",
    )
    emergency_contact_name = fields.Char(string="Emergency Contact Name")
    emergency_contact_phone = fields.Char(string="Emergency Contact Phone")
    preferred_doctor_id = fields.Many2one(
        "res.users",
        string="Preferred Veterinarian",
        domain=lambda self: [
            ("groups_id", "in", self.env.ref("pet_care_management.group_doctor").ids)
        ],
    )
    whatsapp_opt_in = fields.Boolean(
        string="WhatsApp Reminders",
        default=True,
        help="Receive appointment, vaccination, and boarding reminders on WhatsApp.",
    )
    upi_id = fields.Char(
        string="Preferred UPI ID",
        help="Optional UPI handle used for quick billing reference.",
    )

    @api.depends("family_member_ids")
    def _compute_family_member_count(self):
        counts = dict(
            self.env["res.partner"]._read_group(
                [("family_head_id", "in", self.ids)],
                ["family_head_id"],
                ["__count"],
            )
        )
        for partner in self:
            partner.family_member_count = counts.get(partner._origin, 0)

    def _assign_family_code(self):
        sequence = self.env["ir.sequence"]
        for partner in self:
            if partner.is_pet_family and not partner.family_code:
                partner.family_code = sequence.next_by_code("pashumitra.family")

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        partners._assign_family_code()
        return partners

    def write(self, vals):
        res = super().write(vals)
        if vals.get("is_pet_family"):
            self._assign_family_code()
        return res

    def action_view_family_members(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Family Members",
            "res_model": "res.partner",
            "view_mode": "kanban,list,form",
            "domain": [("family_head_id", "=", self.id)],
            "context": {
                "default_family_head_id": self.id,
                "default_is_pet_family": True,
            },
        }
