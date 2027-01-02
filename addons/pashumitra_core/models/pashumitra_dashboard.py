from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class PashumitraDashboard(models.AbstractModel):
    _name = 'pashumitra.dashboard'
    _description = 'PashuMitra Core Dashboard Data Provider'

    @api.model
    def _get_integration_cards(self):
        """Extension hook for Appointment, Medical, and Finance modules.

        Downstream modules may override this method (calling ``super()``) and
        append dicts with keys: ``key``, ``label``, ``value``, ``icon``,
        ``color``, ``action_model``, ``action_domain``.
        """
        return []

    @api.model
    def get_dashboard_data(self):
        """Return live ORM-backed dashboard data scoped to the caller's role."""
        user = self.env.user
        if not user.has_group('pashumitra_core.group_pashumitra_staff'):
            raise AccessError(_('Only PashuMitra staff members can access the clinic dashboard.'))

        company_ids = self.env.companies.ids
        company_domain = [('company_id', 'in', company_ids)]
        Partner = self.env['res.partner']
        Pet = self.env['pet.pet']
        Doc = self.env['pet.document']

        total_owners = Partner.search_count([
            ('is_pet_owner', '=', True),
            ('active', '=', True),
            ('company_id', 'in', company_ids + [False]),
        ])
        total_pets = Pet.search_count(company_domain)
        reactive_pets = Pet.search_count(company_domain + [('is_reactive', '=', True)])

        today = fields.Date.context_today(self)
        soon_date = today + timedelta(days=30)
        expiring_docs = Doc.search_count(company_domain + [
            ('expiry_date', '!=', False),
            ('expiry_date', '<=', soon_date),
        ])

        species_labels = dict(Pet._fields['species'].selection)
        species_groups = Pet._read_group(
            domain=company_domain,
            groupby=['species'],
            aggregates=['__count'],
        )
        species_breakdown = [
            {
                'key': sp,
                'label': species_labels.get(sp, sp or _('Other')),
                'count': count,
            }
            for sp, count in species_groups
        ]
        species_breakdown.sort(key=lambda r: r['count'], reverse=True)

        recent_pets_recs = Pet.search(company_domain, order='create_date desc, id desc', limit=6)
        recent_pets = [
            {
                'id': p.id,
                'pet_code': p.pet_code,
                'name': p.name,
                'owner_name': p.owner_id.display_name,
                'species': species_labels.get(p.species, p.species),
                'temperament': p.temperament,
                'is_reactive': p.is_reactive,
                'registration_date': p.registration_date.isoformat() if p.registration_date else '',
            }
            for p in recent_pets_recs
        ]

        can_view_enquiries = self.env['pashumitra.enquiry'].has_access('read')
        enquiry_stats = {
            'visible': can_view_enquiries,
            'new': 0,
            'in_progress': 0,
            'converted': 0,
            'cancelled': 0,
            'status_overview': [],
            'source_overview': [],
            'recent': [],
        }

        if can_view_enquiries:
            Enquiry = self.env['pashumitra.enquiry']
            status_labels = dict(Enquiry._fields['state'].selection)
            source_labels = dict(Enquiry._fields['source'].selection)

            status_counts = {
                key: count
                for key, count in Enquiry._read_group(
                    domain=company_domain,
                    groupby=['state'],
                    aggregates=['__count'],
                )
            }
            enquiry_stats['new'] = status_counts.get('new', 0)
            enquiry_stats['in_progress'] = status_counts.get('contacted', 0)
            enquiry_stats['converted'] = status_counts.get('converted', 0)
            enquiry_stats['cancelled'] = status_counts.get('lost', 0)
            enquiry_stats['status_overview'] = [
                {'key': k, 'label': status_labels.get(k, k), 'count': status_counts.get(k, 0)}
                for k in ('new', 'contacted', 'converted', 'lost')
            ]

            source_groups = Enquiry._read_group(
                domain=company_domain,
                groupby=['source'],
                aggregates=['__count'],
            )
            enquiry_stats['source_overview'] = sorted(
                [
                    {'key': src, 'label': source_labels.get(src, src), 'count': count}
                    for src, count in source_groups
                ],
                key=lambda r: r['count'],
                reverse=True,
            )

            recent_enq_recs = Enquiry.search(company_domain, order='create_date desc, id desc', limit=6)
            enquiry_stats['recent'] = [
                {
                    'id': e.id,
                    'name': e.name,
                    'customer_name': e.customer_name,
                    'pet_name': e.pet_name or '',
                    'enquiry_type': dict(Enquiry._fields['enquiry_type'].selection).get(e.enquiry_type, e.enquiry_type),
                    'source': source_labels.get(e.source, e.source),
                    'state': e.state,
                    'state_label': status_labels.get(e.state, e.state),
                    'assigned_name': e.assigned_user_id.name if e.assigned_user_id else '',
                }
                for e in recent_enq_recs
            ]

        return {
            'user_name': user.name,
            'is_manager': user.has_group('pashumitra_core.group_pashumitra_manager'),
            'kpis': {
                'total_owners': total_owners,
                'total_pets': total_pets,
                'reactive_pets': reactive_pets,
                'expiring_docs': expiring_docs,
            },
            'species_breakdown': species_breakdown,
            'recent_pets': recent_pets,
            'enquiries': enquiry_stats,
            'integration_cards': self._get_integration_cards(),
        }
