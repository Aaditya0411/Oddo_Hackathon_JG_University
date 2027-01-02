from datetime import timedelta

from odoo import fields
from odoo.tests.common import TransactionCase


class TestPashuMitraPharmacy(TransactionCase):
    def test_expiry_status_computation(self):
        med = self.env.ref("pashumitra_pharmacy.med_amoxicillin").product_variant_id
        now = fields.Datetime.now()
        expired = self.env["stock.lot"].create(
            {"name": "TEST-EXP", "product_id": med.id, "expiration_date": now - timedelta(days=2)}
        )
        soon = self.env["stock.lot"].create(
            {"name": "TEST-SOON", "product_id": med.id, "expiration_date": now + timedelta(days=10)}
        )
        ok = self.env["stock.lot"].create(
            {"name": "TEST-OK", "product_id": med.id, "expiration_date": now + timedelta(days=120)}
        )
        self.assertEqual(expired.expiry_status, "expired")
        self.assertEqual(soon.expiry_status, "expiring_soon")
        self.assertEqual(ok.expiry_status, "ok")

    def test_reorder_wizard_creates_po(self):
        med_tmpl = self.env.ref("pashumitra_pharmacy.med_dewormer")
        supplier = self.env["res.partner"].create({"name": "Test Pharma Vendor", "supplier_rank": 1})
        wizard = self.env["pashumitra.pharmacy.reorder.wizard"].create(
            {
                "product_tmpl_id": med_tmpl.id,
                "partner_id": supplier.id,
                "quantity": 25.0,
                "unit_price": 100.0,
            }
        )
        action = wizard.action_create_po()
        po = self.env["purchase.order"].browse(action["res_id"])
        self.assertEqual(po.partner_id, supplier)
        self.assertEqual(po.order_line.product_qty, 25.0)
