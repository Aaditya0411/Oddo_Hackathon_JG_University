from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase


class TestPashuMitraClinical(TransactionCase):
    def setUp(self):
        super().setUp()
        self.owner = self.env["res.partner"].create({"name": "Clinical Owner", "is_pet_family": True})
        self.pet = self.env["animal"].create(
            {
                "name": "Buddy",
                "owner_id": self.owner.id,
                "species_id": self.env.ref("animal.dog").id,
                "breed_id": self.env.ref("pet_care_management.breed_dog_unknown").id,
                "gender": "male",
            }
        )
        self.doctor = self.env["res.users"].create(
            {
                "name": "Test Vet",
                "login": "test_pm_vet",
                "groups_id": [(6, 0, [self.env.ref("pet_care_management.group_doctor").id])],
            }
        )
        self.groomer = self.env["res.users"].create(
            {
                "name": "Test Groomer",
                "login": "test_pm_groomer",
                "groups_id": [(6, 0, [self.env.ref("pet_care_management.group_groomer").id])],
            }
        )

    def test_medical_record_and_prescription_workflow(self):
        rec = self.env["pet.medical.record"].with_user(self.doctor).create(
            {
                "pet_id": self.pet.id,
                "doctor_id": self.doctor.id,
                "chief_complaint": "Routine fever check",
                "weight": 18.2,
                "diagnosis": "Mild viral fever",
            }
        )
        self.assertTrue(rec.name.startswith("MED/"))
        self.assertEqual(self.pet.weight, 18.2)

        # Groomer cannot read medical records
        with self.assertRaises(AccessError):
            rec.with_user(self.groomer).read(["diagnosis"])

        med = self.env.ref("pashumitra_pharmacy.med_amoxicillin").product_variant_id
        rx = self.env["pet.prescription"].with_user(self.doctor).create(
            {
                "pet_id": self.pet.id,
                "medical_record_id": rec.id,
                "doctor_id": self.doctor.id,
                "line_ids": [(0, 0, {"product_id": med.id, "dosage": "1 tab", "frequency": "bd", "quantity": 10})],
            }
        )
        rx.with_user(self.doctor).action_issue()
        self.assertEqual(rx.state, "issued")
        rx.with_user(self.doctor).action_dispense()
        self.assertEqual(rx.state, "dispensed")
        self.assertTrue(rx.picking_id)

    def test_wellness_plan_defaults(self):
        puppy = self.env["pet.wellness.plan"].create(
            {"pet_id": self.pet.id, "plan_type": "puppy_starter"}
        )
        annual = self.env["pet.wellness.plan"].create(
            {"pet_id": self.pet.id, "plan_type": "annual_wellness"}
        )
        self.assertEqual(puppy.price, 4500.0)
        self.assertEqual(annual.price, 8000.0)
