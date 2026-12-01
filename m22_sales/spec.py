# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Customer, resource='sales.customer', slug='sales/customers', label='Customer',
        search_fields=['name', 'phone'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Sale, resource='sales.sale', slug='sales/sales', label='Sale',
        search_fields=['number', 'customer_name'], filter_fields=['state', 'kind', 'store', 'cashier'],
        sensitive={}, workflow={'OPEN': ['COMPLETED', 'VOID'], 'COMPLETED': ['RETURNED'], 'RETURNED': [], 'VOID': []}, workflow_field='state',
        actions={'void': {'to': 'VOID', 'perm': 'approve'}}, tabs={'lines': {'model': 'm22_sales.SaleLine', 'fk': 'sale'}}, stats={'completed': {'state': 'COMPLETED'}, 'open': {'state': 'OPEN'}}, sync=False,
        scope_field='cashier', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.SaleLine, resource='sales.sale_line', slug='sales/sale-lines', label='SaleLine',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='sale', sensitive_read=False),
    ModelSpec(
        model=m.SaleReturn, resource='sales.sale_return', slug='sales/sale-returns', label='SaleReturn',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['REFUNDED'], 'REJECTED': [], 'REFUNDED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'refund': {'to': 'REFUNDED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='sale', sensitive_read=False),
    ModelSpec(
        model=m.CashUp, resource='sales.cash_up', slug='sales/cash-ups', label='CashUp',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'OPEN': ['SUBMITTED'], 'SUBMITTED': ['APPROVED', 'OPEN'], 'APPROVED': []}, workflow_field='state',
        actions={'submit': {'to': 'SUBMITTED', 'perm': 'update'}, 'approve': {'to': 'APPROVED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='date', sensitive_read=False),
]
