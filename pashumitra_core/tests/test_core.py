from odoo.tests.common import TransactionCase


class TestPashuMitraCore(TransactionCase):
    def test_family_code_and_pet_code_assigned(self):
        family = self.env["res.partner"].create(
            {
                "name": "Test Family",
                "is_pet_family": True,
                "phone": "+91 90000 00001",
            }
        )
        self.assertTrue(family.family_code, "Pet family should get an automatic Family ID")

        pet = self.env["animal"].create(
            {
                "name": "Kaju",
                "owner_id": family.id,
                "species_id": self.env.ref("animal.dog").id,
                "breed_id": self.env.ref("pet_care_management.breed_dog_unknown").id,
                "gender": "male",
            }
        )
        self.assertTrue(pet.pet_code, "Pet should get an automatic Pet ID")
        self.assertEqual(pet.owner_family_code, family.family_code)

    def test_family_member_count(self):
        head = self.env["res.partner"].create(
            {"name": "Primary Owner", "is_pet_family": True}
        )
        self.env["res.partner"].create(
            {"name": "Secondary Member", "is_pet_family": True, "family_head_id": head.id}
        )
        head.invalidate_recordset(["family_member_count"])
        self.assertEqual(head.family_member_count, 1)
