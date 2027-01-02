from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestPashuMitraBoarding(TransactionCase):
    def setUp(self):
        super().setUp()
        self.owner = self.env["res.partner"].create(
            {"name": "Boarding Owner", "is_pet_family": True}
        )
        self.dog = self.env["animal"].create(
            {
                "name": "Rocky",
                "owner_id": self.owner.id,
                "species_id": self.env.ref("animal.dog").id,
                "breed_id": self.env.ref("pet_care_management.breed_dog_unknown").id,
                "gender": "male",
            }
        )
        self.cat = self.env["animal"].create(
            {
                "name": "Kitty",
                "owner_id": self.owner.id,
                "species_id": self.env.ref("animal.cat").id,
                "breed_id": self.env.ref("pet_care_management.breed_cat_unknown").id,
                "gender": "female",
            }
        )
        self.dog_kennel = self.env.ref("pashumitra_boarding.kennel_dog_03")
        self.cat_kennel = self.env.ref("pashumitra_boarding.kennel_cat_03")

    def test_twelve_kennels_exist(self):
        dogs = self.env["pet.kennel"].search_count([("species_type", "=", "dog")])
        cats = self.env["pet.kennel"].search_count([("species_type", "=", "cat")])
        self.assertEqual(dogs, 8)
        self.assertEqual(cats, 4)

    def test_species_constraint(self):
        now = fields.Datetime.now()
        with self.assertRaises(ValidationError):
            self.env["pet.boarding"].create(
                {
                    "pet_id": self.dog.id,
                    "kennel_id": self.cat_kennel.id,
                    "check_in": now,
                    "check_out": now + timedelta(days=2),
                }
            )

    def test_overlap_constraint_and_billing(self):
        now = fields.Datetime.now()
        stay = self.env["pet.boarding"].create(
            {
                "pet_id": self.dog.id,
                "kennel_id": self.dog_kennel.id,
                "check_in": now,
                "check_out": now + timedelta(days=3),
            }
        )
        self.assertEqual(stay.nights, 3)
        self.assertEqual(stay.estimated_total, 2700.0)

        with self.assertRaises(ValidationError):
            self.env["pet.boarding"].create(
                {
                    "pet_id": self.dog.id,
                    "kennel_id": self.dog_kennel.id,
                    "check_in": now + timedelta(days=1),
                    "check_out": now + timedelta(days=4),
                }
            )

        stay.action_check_in()
        self.assertEqual(self.dog_kennel.state, "occupied")
        stay.action_check_out()
        self.assertEqual(self.dog_kennel.state, "cleaning")
        action = stay.action_create_sales_order()
        self.assertEqual(stay.state, "invoiced")
        self.assertTrue(action["res_id"])
