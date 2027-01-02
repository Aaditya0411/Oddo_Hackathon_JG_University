from odoo import _, api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_medicine = fields.Boolean(
        string='Pharmacy / Medicine',
        default=False,
        help='Marks this product as a veterinary pharmacy item tracked for expiry and low stock.',
    )
    pashumitra_service_category = fields.Selection(
        selection=[
            ('vet_healthcare', 'Veterinary Healthcare (Exempt 0% GST)'),
            ('pharmacy', 'Pharmacy / Medicine (12% GST)'),
            ('grooming', 'Grooming Service (18% GST)'),
            ('boarding', 'Boarding Service (18% GST)'),
            ('package', 'Wellness Package (18% GST)'),
            ('other', 'Other'),
        ],
        string='Clinic GST Category',
        default='other',
    )
    hsn_sac_code = fields.Char(string='HSN / SAC Code')
    active_ingredient = fields.Char(string='Active Ingredient / Composition')
    prescription_required = fields.Boolean(string='Prescription Required', default=False)
    min_stock_qty = fields.Float(
        string='Low-Stock Alert Threshold',
        default=10.0,
    )
    is_low_stock = fields.Boolean(
        string='Low Stock',
        compute='_compute_is_low_stock',
        search='_search_is_low_stock',
    )

    @api.depends('is_medicine', 'qty_available', 'min_stock_qty', 'is_storable')
    def _compute_is_low_stock(self):
        for tmpl in self:
            tmpl.is_low_stock = bool(
                tmpl.is_medicine
                and tmpl.is_storable
                and tmpl.qty_available <= tmpl.min_stock_qty
            )

    def _search_is_low_stock(self, operator, value):
        if operator != '=':
            return NotImplemented
        meds = self.search([('is_medicine', '=', True), ('is_storable', '=', True)])
        low_ids = meds.filtered(lambda t: t.qty_available <= t.min_stock_qty).ids
        if value:
            return [('id', 'in', low_ids)]
        return [('id', 'not in', low_ids)]
