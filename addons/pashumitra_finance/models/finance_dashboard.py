from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class PashumitraDashboardFinanceExtend(models.AbstractModel):
    _inherit = 'pashumitra.dashboard'

    @api.model
    def _get_integration_cards(self):
        cards = super()._get_integration_cards()
        if self.env['product.template'].has_access('read'):
            low_stock = self.env['product.template'].search_count([('is_low_stock', '=', True)])
            cards.append({
                'key': 'low_stock_meds',
                'label': _('Low-Stock Medicines'),
                'value': low_stock,
                'action_model': 'product.template',
                'action_domain': [('is_low_stock', '=', True)],
            })
        if self.env['stock.lot'].has_access('read'):
            expiring = self.env['stock.lot'].search_count([('pashumitra_expiry_status', 'in', ['expired', 'expiring_soon'])])
            cards.append({
                'key': 'expiring_batches',
                'label': _('Expiring Batches'),
                'value': expiring,
                'action_model': 'stock.lot',
                'action_domain': [('pashumitra_expiry_status', 'in', ['expired', 'expiring_soon'])],
            })
        return cards


class PashumitraFinanceDashboard(models.AbstractModel):
    _name = 'pashumitra.finance.dashboard'
    _description = 'Inventory, Pharmacy & Finance OWL 3 Dashboard Provider'

    @api.model
    def get_dashboard_data(self):
        user = self.env.user
        if not user.has_group('pashumitra_core.group_pashumitra_staff'):
            raise AccessError(_('Only PashuMitra staff can access the Finance & Inventory dashboard.'))

        company_ids = self.env.companies.ids
        today = fields.Date.context_today(self)
        soon = today + timedelta(days=30)

        low_stock_count = self.env['product.template'].search_count([('is_low_stock', '=', True)]) if self.env['product.template'].has_access('read') else 0
        expiring_count = self.env['stock.lot'].search_count([('pashumitra_expiry_status', '=', 'expiring_soon')]) if self.env['stock.lot'].has_access('read') else 0
        expired_count = self.env['stock.lot'].search_count([('pashumitra_expiry_status', '=', 'expired')]) if self.env['stock.lot'].has_access('read') else 0

        can_account = self.env['account.move'].has_access('read')
        open_invoices = 0
        vendor_bills = 0
        collected_revenue = 0.0
        if can_account:
            Move = self.env['account.move']
            open_invoices = Move.search_count([
                ('company_id', 'in', company_ids),
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'posted'),
                ('payment_state', 'in', ('not_paid', 'partial')),
            ])
            vendor_bills = Move.search_count([
                ('company_id', 'in', company_ids),
                ('move_type', '=', 'in_invoice'),
                ('state', '=', 'posted'),
                ('payment_state', 'in', ('not_paid', 'partial')),
            ])
            paid_moves = Move.search([
                ('company_id', 'in', company_ids),
                ('move_type', '=', 'out_invoice'),
                ('state', '=', 'posted'),
                ('payment_state', 'in', ('paid', 'in_payment')),
            ])
            collected_revenue = sum(paid_moves.mapped('amount_total'))

        active_plans = self.env['pashumitra.wellness.subscription'].search_count([
            ('company_id', 'in', company_ids),
            ('state', '=', 'active'),
        ])
        expiring_plans = self.env['pashumitra.wellness.subscription'].search_count([
            ('company_id', 'in', company_ids),
            ('state', '=', 'active'),
            ('expiry_date', '<=', soon),
        ])

        return {
            'user_name': user.name,
            'currency_symbol': self.env.company.currency_id.symbol or '₹',
            'can_account': can_account,
            'kpis': {
                'low_stock': low_stock_count,
                'expiring_batches': expiring_count,
                'expired_batches': expired_count,
                'open_invoices': open_invoices,
                'vendor_bills': vendor_bills,
                'collected_revenue': round(collected_revenue, 2),
                'active_plans': active_plans,
                'expiring_plans': expiring_plans,
            },
        }
