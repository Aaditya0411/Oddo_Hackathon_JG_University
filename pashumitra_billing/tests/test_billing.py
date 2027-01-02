from odoo.tests.common import TransactionCase


class TestPashuMitraBilling(TransactionCase):
    def test_dashboard_data_returns_real_structure(self):
        data = self.env["pashumitra.dashboard"].get_dashboard_data()
        self.assertIn("kennels_total", data)
        self.assertIn("monthly_revenue", data)
        self.assertIn("payment_breakdown", data)
        self.assertEqual(data["dogs_total"], 8)
        self.assertEqual(data["cats_total"], 4)
