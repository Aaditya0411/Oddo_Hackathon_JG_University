from datetime import timedelta

from odoo import _, api, fields, models


class StockLot(models.Model):
    _inherit = 'stock.lot'

    pashumitra_expiry_date = fields.Date(
        string='Expiry Date',
        index=True,
        tracking=True,
    )
    pashumitra_expiry_status = fields.Selection(
        selection=[
            ('no_expiry', 'No Expiry'),
            ('valid', 'Valid'),
            ('expiring_soon', 'Expiring Soon (30d)'),
            ('expired', 'Expired'),
        ],
        string='Expiry Status',
        compute='_compute_pashumitra_expiry_status',
        search='_search_pashumitra_expiry_status',
    )

    @api.depends('pashumitra_expiry_date')
    def _compute_pashumitra_expiry_status(self):
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=30)
        for lot in self:
            if not lot.pashumitra_expiry_date:
                lot.pashumitra_expiry_status = 'no_expiry'
            elif lot.pashumitra_expiry_date < today:
                lot.pashumitra_expiry_status = 'expired'
            elif lot.pashumitra_expiry_date <= soon:
                lot.pashumitra_expiry_status = 'expiring_soon'
            else:
                lot.pashumitra_expiry_status = 'valid'

    def _search_pashumitra_expiry_status(self, operator, value):
        if operator != '=':
            return NotImplemented
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=30)
        if value == 'expired':
            return [('pashumitra_expiry_date', '<', today)]
        if value == 'expiring_soon':
            return [('pashumitra_expiry_date', '>=', today), ('pashumitra_expiry_date', '<=', soon)]
        if value == 'valid':
            return [('pashumitra_expiry_date', '>', soon)]
        if value == 'no_expiry':
            return [('pashumitra_expiry_date', '=', False)]
        return [('id', '=', False)]

    @api.model
    def _cron_check_expiry_and_low_stock(self):
        """Schedule alert activities for expiring batches and low-stock medicines."""
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=30)
        manager_group = self.env.ref('pashumitra_core.group_pashumitra_manager', raise_if_not_found=False)
        target_user = manager_group.user_ids[:1] if manager_group and manager_group.user_ids else self.env.ref('base.user_admin')

        expiring = self.search([
            ('pashumitra_expiry_date', '!=', False),
            ('pashumitra_expiry_date', '<=', soon),
        ])
        for lot in expiring:
            existing = self.env['mail.activity'].search([
                ('res_model', '=', 'stock.lot'),
                ('res_id', '=', lot.id),
                ('summary', 'ilike', 'Expiry Alert'),
            ], limit=1)
            if not existing:
                lot.activity_schedule(
                    'mail.mail_activity_data_todo',
                    date_deadline=max(today, lot.pashumitra_expiry_date),
                    summary=_('Expiry Alert: Batch %(lot)s (%(prod)s)', lot=lot.name, prod=lot.product_id.display_name),
                    user_id=target_user.id,
                )

        low_meds = self.env['product.template'].search([('is_low_stock', '=', True)])
        for tmpl in low_meds:
            existing = self.env['mail.activity'].search([
                ('res_model', '=', 'product.template'),
                ('res_id', '=', tmpl.id),
                ('summary', 'ilike', 'Low Stock Alert'),
            ], limit=1)
            if not existing:
                tmpl.activity_schedule(
                    'mail.mail_activity_data_todo',
                    date_deadline=today,
                    summary=_('Low Stock Alert: %(prod)s (%(qty).1f on hand)', prod=tmpl.name, qty=tmpl.qty_available),
                    user_id=target_user.id,
                )
