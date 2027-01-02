from datetime import timedelta

from odoo import _, api, fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    days_to_expiry = fields.Integer(
        string="Days to Expiry",
        compute="_compute_expiry_status",
    )
    expiry_status = fields.Selection(
        [
            ("no_expiry", "No Expiry"),
            ("ok", "Healthy"),
            ("expiring_soon", "Expiring Soon"),
            ("expired", "Expired"),
        ],
        string="Expiry Status",
        compute="_compute_expiry_status",
    )

    @api.depends("expiration_date")
    def _compute_expiry_status(self):
        today = fields.Date.context_today(self)
        alert_days = self.env.company.pharmacy_expiry_alert_days or 30
        for lot in self:
            if not lot.expiration_date:
                lot.days_to_expiry = 0
                lot.expiry_status = "no_expiry"
                continue
            exp_date = fields.Date.to_date(lot.expiration_date)
            delta = (exp_date - today).days
            lot.days_to_expiry = delta
            if delta < 0:
                lot.expiry_status = "expired"
            elif delta <= alert_days:
                lot.expiry_status = "expiring_soon"
            else:
                lot.expiry_status = "ok"

    @api.model
    def _cron_check_pharmacy_alerts(self):
        """Create manager activities for expiring/expired batches and low-stock medicines."""
        today = fields.Date.context_today(self)
        alert_days = self.env.company.pharmacy_expiry_alert_days or 30
        threshold_dt = fields.Datetime.to_datetime(today + timedelta(days=alert_days))
        manager_group = self.env.ref("pet_care_management.group_manager", raise_if_not_found=False)
        managers = manager_group.users if manager_group else self.env.user
        target_user = managers[:1] or self.env.user
        todo_type = self.env.ref("mail.mail_activity_data_todo")

        # 1. Expiring or expired medicine batches with stock on hand
        lots = self.search(
            [
                ("product_id.is_pet_medicine", "=", True),
                ("expiration_date", "!=", False),
                ("expiration_date", "<=", threshold_dt),
                ("product_qty", ">", 0),
            ]
        )
        for lot in lots:
            existing = self.env["mail.activity"].search_count(
                [
                    ("res_model", "=", "stock.lot"),
                    ("res_id", "=", lot.id),
                    ("summary", "ilike", "Expiry Alert"),
                ]
            )
            if existing:
                continue
            status_label = _("EXPIRED") if lot.expiry_status == "expired" else _("Expiring Soon")
            lot.activity_schedule(
                activity_type_id=todo_type.id,
                user_id=target_user.id,
                summary=f"Expiry Alert ({status_label}): {lot.product_id.display_name}",
                note=_(
                    "Batch %(lot)s for %(product)s (Qty: %(qty)s) expires on %(date)s.",
                    lot=lot.name,
                    product=lot.product_id.display_name,
                    qty=lot.product_qty,
                    date=fields.Date.to_date(lot.expiration_date),
                ),
            )

        # 2. Low-stock medicines
        medicines = self.env["product.template"].search([("is_pet_medicine", "=", True)])
        for med in medicines.filtered(lambda p: p.qty_available <= p.min_stock_alert_qty):
            existing = self.env["mail.activity"].search_count(
                [
                    ("res_model", "=", "product.template"),
                    ("res_id", "=", med.id),
                    ("summary", "ilike", "Low Stock Alert"),
                ]
            )
            if existing:
                continue
            med.activity_schedule(
                activity_type_id=todo_type.id,
                user_id=target_user.id,
                summary=f"Low Stock Alert: {med.name}",
                note=_(
                    "Available stock for %(product)s is %(qty)s (threshold: %(min)s). Please reorder.",
                    product=med.name,
                    qty=med.qty_available,
                    min=med.min_stock_alert_qty,
                ),
            )
