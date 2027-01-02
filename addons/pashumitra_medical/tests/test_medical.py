from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import TransactionCase
from odoo.tools import BinaryBytes


class TestPashumitraMedical(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner_a = cls.env['res.partner'].create({'name': 'Med Owner A', 'email': 'meda@pm.test', 'is_pet_owner': True})
        cls.owner_b = cls.env['res.partner'].create({'name': 'Med Owner B', 'email': 'medb@pm.test', 'is_pet_owner': True})
        cls.pet_a = cls.env['pet.pet'].create({'name': 'MedBruno', 'owner_id': cls.owner_a.id, 'species': 'dog', 'weight': 20.0})
        cls.pet_b = cls.env['pet.pet'].create({'name': 'MedSimba', 'owner_id': cls.owner_b.id, 'species': 'cat', 'weight': 4.0})
        cls.vet = cls.env['res.users'].create({'name': 'Dr Med', 'login': 'dr_med_tc', 'group_ids': [(6, 0, [cls.env.ref('pashumitra_core.group_pashumitra_vet').id])]})
        cls.caretaker = cls.env['res.users'].create({'name': 'Care Med', 'login': 'care_med_tc', 'group_ids': [(6, 0, [cls.env.ref('pashumitra_core.group_pashumitra_caretaker').id])]})
        cls.portal_a = cls.env['res.users'].create({'name': 'PA Med', 'login': 'pa_med_tc', 'partner_id': cls.owner_a.id, 'group_ids': [(6, 0, [cls.env.ref('base.group_portal').id])]})
        cls.kennel = cls.env.ref('pashumitra_medical.kennel_medium_1')

    def test_medical_and_prescription(self):
        med = self.env['pet.medical.record'].with_user(self.vet).create({
            'pet_id': self.pet_a.id,
            'symptoms': 'Fever',
            'diagnosis': 'Viral infection',
            'follow_up_date': fields.Date.today() + timedelta(days=7),
        })
        self.assertTrue(med.name.startswith('MED/'))
        med.action_confirm()
        rx = self.env['pet.prescription'].with_user(self.vet).create({
            'medical_record_id': med.id,
            'pet_id': self.pet_a.id,
            'owner_id': self.owner_a.id,
        })
        with self.assertRaises(UserError):
            rx.action_issue()
        self.env['pet.prescription.line'].with_user(self.vet).create({
            'prescription_id': rx.id,
            'medicine_name': 'Amoxicillin',
            'dosage': '250mg',
            'frequency': 'Twice daily',
            'duration': '5 days',
        })
        rx.action_issue()
        self.assertEqual(rx.state, 'issued')
        self.assertEqual(med.prescription_count, 1)
        med.action_complete()
        with self.assertRaises(AccessError):
            self.env['pet.medical.record'].with_user(self.portal_a).search([])
        self.assertEqual(self.env['pet.prescription'].with_user(self.portal_a).search([]).ids, [rx.id])

    def test_vaccination_and_reminder(self):
        today = fields.Date.today()
        with self.assertRaises(ValidationError):
            self.env['pet.vaccination'].create({
                'vaccine_name': 'Bad', 'pet_id': self.pet_a.id, 'owner_id': self.owner_a.id,
                'vaccination_date': today, 'next_due_date': today - timedelta(days=1),
            })
        vax = self.env['pet.vaccination'].create({
            'vaccine_name': 'Rabies', 'pet_id': self.pet_a.id, 'owner_id': self.owner_a.id,
            'vaccination_date': today - timedelta(days=360), 'next_due_date': today + timedelta(days=5),
        })
        self.assertEqual(vax.due_status, 'due_soon')
        self.env['pet.vaccination']._cron_send_vaccination_reminders()
        first_ts = vax.reminder_sent_at
        self.assertTrue(first_ts)
        self.env['pet.vaccination']._cron_send_vaccination_reminders()
        self.assertEqual(vax.reminder_sent_at, first_ts)

    def test_weight_sync(self):
        self.env['pet.weight.history'].with_user(self.caretaker).create({
            'pet_id': self.pet_a.id, 'weight_kg': 23.4,
        })
        self.assertAlmostEqual(self.pet_a.weight, 23.4, places=2)

    def test_boarding_kennel_conflict_and_checklists(self):
        today = fields.Date.today()
        b1 = self.env['pet.boarding'].with_user(self.caretaker).create({
            'pet_id': self.pet_a.id, 'owner_id': self.owner_a.id, 'kennel_id': self.kennel.id,
            'check_in_date': today, 'check_out_date': today + timedelta(days=3),
        })
        b1.action_confirm()
        b1.action_check_in()
        b2 = self.env['pet.boarding'].create({
            'pet_id': self.pet_b.id, 'owner_id': self.owner_b.id, 'kennel_id': self.kennel.id,
            'check_in_date': today + timedelta(days=1), 'check_out_date': today + timedelta(days=4),
        })
        with self.assertRaises(ValidationError):
            b2.action_confirm()
        feed = self.env['pet.boarding.feeding'].with_user(self.caretaker).create({
            'boarding_id': b1.id, 'food_details': 'Kibble 200g',
        })
        feed.action_mark_done()
        self.assertTrue(feed.is_done)
        photo = self.env['pet.boarding.photo'].with_user(self.caretaker).create({
            'boarding_id': b1.id, 'caption': 'Happy pup', 'image': BinaryBytes(b'\x89PNG\r\n\x1a\n', filename='pup.png'),
            'is_portal_visible': True,
        })
        self.assertEqual(self.env['pet.boarding.photo'].with_user(self.portal_a).search([]).ids, [photo.id])
        b1.action_check_out()
        self.assertEqual(b1.state, 'checked_out')
