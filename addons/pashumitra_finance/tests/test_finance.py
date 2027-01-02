from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests.common import TransactionCase


class TestPashumitraFinance(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner_a = cls.env['res.partner'].create({'name': 'Fin Owner A', 'email': 'fina@pm.test', 'is_pet_owner': True})
        cls.owner_b = cls.env['res.partner'].create({'name': 'Fin Owner B', 'email': 'finb@pm.test', 'is_pet_owner': True})
        cls.pet_a = cls.env['pet.pet'].create({'name': 'FinBruno', 'owner_id': cls.owner_a.id, 'species': 'dog'})
        cls.pet_b = cls.env['pet.pet'].create({'name': 'FinSimba', 'owner_id': cls.owner_b.id, 'species': 'cat'})
        cls.portal_a = cls.env['res.users'].create({'name': 'FinPA', 'login': 'fin_pa_tc', 'partner_id': cls.owner_a.id, 'group_ids': [(6, 0, [cls.env.ref('base.group_portal').id])]})
        cls.groomer = cls.env['res.users'].create({'name': 'FinGroom', 'login': 'fin_gr_tc', 'group_ids': [(6, 0, [cls.env.ref('pashumitra_core.group_pashumitra_groomer').id])]})
        cls.mgr = cls.env['res.users'].create({'name': 'FinMgr', 'login': 'fin_mg_tc', 'group_ids': [(6, 0, [cls.env.ref('pashumitra_core.group_pashumitra_manager').id])]})

    def test_pharmacy_low_stock_and_batch_expiry(self):
        tmpl = self.env['product.template'].create({
            'name': 'Amoxicillin Vet 250mg',
            'type': 'consu',
            'is_storable': True,
            'tracking': 'lot',
            'is_medicine': True,
            'pashumitra_service_category': 'pharmacy',
            'min_stock_qty': 10.0,
        })
        self.assertTrue(tmpl.is_low_stock)
        self.assertIn(tmpl.id, self.env['product.template'].search([('is_low_stock', '=', True)]).ids)

        lot_exp = self.env['stock.lot'].create({
            'name': 'BATCH-EXP-01',
            'product_id': tmpl.product_variant_id.id,
            'pashumitra_expiry_date': fields.Date.today() - timedelta(days=2),
        })
        lot_soon = self.env['stock.lot'].create({
            'name': 'BATCH-SOON-01',
            'product_id': tmpl.product_variant_id.id,
            'pashumitra_expiry_date': fields.Date.today() + timedelta(days=10),
        })
        self.assertEqual(lot_exp.pashumitra_expiry_status, 'expired')
        self.assertEqual(lot_soon.pashumitra_expiry_status, 'expiring_soon')
        self.env['stock.lot']._cron_check_expiry_and_low_stock()

    def test_differentiated_gst_taxes(self):
        t0 = self.env.ref('pashumitra_finance.tax_gst_0_vet')
        t12 = self.env.ref('pashumitra_finance.tax_gst_12_pharmacy')
        t18 = self.env.ref('pashumitra_finance.tax_gst_18_services')
        self.assertEqual(t0.amount, 0.0)
        self.assertEqual(t12.amount, 12.0)
        self.assertEqual(t18.amount, 18.0)

    def test_wellness_plan_consumption_expiry_and_portal(self):
        plan = self.env['pashumitra.wellness.plan'].create({
            'name': 'Mini Plan', 'code': 'WP-MINI-TC', 'duration_days': 30, 'total_sessions': 2, 'price': 1000.0,
        })
        sub = self.env['pashumitra.wellness.subscription'].create({
            'plan_id': plan.id, 'owner_id': self.owner_a.id, 'pet_id': self.pet_a.id,
        })
        self.assertTrue(sub.name.startswith('PLN/'))
        sub.action_activate()
        sub.action_consume_session('Visit 1')
        self.assertEqual(sub.remaining_sessions, 1)
        sub.action_consume_session('Visit 2')
        self.assertEqual(sub.state, 'exhausted')
        with self.assertRaises(UserError):
            sub.action_consume_session('Visit 3')

        # Expired plan blocked
        sub_exp = self.env['pashumitra.wellness.subscription'].create({
            'plan_id': plan.id, 'owner_id': self.owner_b.id, 'pet_id': self.pet_b.id,
            'start_date': fields.Date.today() - timedelta(days=60),
        })
        sub_exp.action_activate()
        self.env['pashumitra.wellness.subscription']._cron_expire_wellness_plans()
        self.assertEqual(sub_exp.state, 'expired')

        # Portal isolation
        self.assertEqual(self.env['pashumitra.wellness.subscription'].with_user(self.portal_a).search([]).ids, [sub.id])
        with self.assertRaises(AccessError):
            self.env['pashumitra.finance.dashboard'].with_user(self.portal_a).get_dashboard_data()

        # Groomer cannot access finance dashboard accounting totals
        g_dash = self.env['pashumitra.finance.dashboard'].with_user(self.groomer).get_dashboard_data()
        self.assertFalse(g_dash['can_account'])

    def test_wellness_invoice_creation_and_dashboard(self):
        # Ensure a sale journal and income account exist on bare test DBs without a CoA loaded.
        company = self.env.company
        india = self.env.ref('base.in')
        company.write({'country_id': india.id, 'account_fiscal_country_id': india.id})
        journal = self.env['account.journal'].search([('company_id', '=', company.id), ('type', '=', 'sale')], limit=1)
        if not journal:
            income_acc = self.env['account.account'].create({
                'name': 'Test Clinic Revenue', 'code': '400001', 'account_type': 'income',
            })
            rec_acc = self.env['account.account'].create({
                'name': 'Test Receivable', 'code': '120001', 'account_type': 'asset_receivable', 'reconcile': True,
            })
            self.owner_a.property_account_receivable_id = rec_acc
            self.env['account.journal'].create({
                'name': 'Test Sales Journal', 'code': 'TSAL', 'type': 'sale',
                'company_id': company.id, 'default_account_id': income_acc.id,
            })
        plan = self.env.ref('pashumitra_finance.plan_annual_puppy')
        sub = self.env['pashumitra.wellness.subscription'].create({
            'plan_id': plan.id, 'owner_id': self.owner_a.id, 'pet_id': self.pet_a.id,
        })
        sub.action_create_invoice()
        self.assertTrue(sub.invoice_id)
        self.assertEqual(sub.invoice_id.move_type, 'out_invoice')
        self.assertEqual(sub.invoice_id.pet_id, self.pet_a)
        with self.assertRaises(UserError):
            sub.action_create_invoice()
        core_dash = self.env['pashumitra.dashboard'].with_user(self.mgr).get_dashboard_data()
        keys = {c['key'] for c in core_dash['integration_cards']}
        self.assertIn('low_stock_meds', keys)
        self.assertIn('expiring_batches', keys)
