# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Store, resource='inventory.store', slug='inventory/stores', label='Store',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ProductCategory, resource='inventory.product_category', slug='inventory/product-categories', label='ProductCategory',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Product, resource='inventory.product', slug='inventory/products', label='Product',
        search_fields=['name', 'sku', 'barcode'], filter_fields=['category', 'sellable'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'stock': {'model': 'm23_inventory.StockLevel', 'fk': 'product'}, 'movements': {'model': 'm23_inventory.StockMovement', 'fk': 'product'}}, stats={'sellable': {'sellable': True}}, sync=False,
        scope_field='created_by', title_field='sku', sensitive_read=False),
    ModelSpec(
        model=m.StockLevel, resource='inventory.stock_level', slug='inventory/stock-levels', label='StockLevel',
        search_fields=[], filter_fields=['store', 'product'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='store', sensitive_read=False),
    ModelSpec(
        model=m.StockMovement, resource='inventory.stock_movement', slug='inventory/stock-movements', label='StockMovement',
        search_fields=[], filter_fields=['store', 'product', 'kind'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='store', sensitive_read=False),
    ModelSpec(
        model=m.StockTransfer, resource='inventory.stock_transfer', slug='inventory/stock-transfers', label='StockTransfer',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['IN_TRANSIT'], 'IN_TRANSIT': ['RECEIVED'], 'RECEIVED': [], 'REJECTED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'ship': {'to': 'IN_TRANSIT', 'perm': 'update'}, 'receive': {'to': 'RECEIVED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='from_store', sensitive_read=False),
    ModelSpec(
        model=m.StockCount, resource='inventory.stock_count', slug='inventory/stock-counts', label='StockCount',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'OPEN': ['SUBMITTED'], 'SUBMITTED': ['APPROVED', 'OPEN'], 'APPROVED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}}, tabs={'lines': {'model': 'm23_inventory.StockCountLine', 'fk': 'count'}}, stats={}, sync=False,
        scope_field='created_by', title_field='store', sensitive_read=False),
    ModelSpec(
        model=m.StockCountLine, resource='inventory.stock_count_line', slug='inventory/stock-count-lines', label='StockCountLine',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='count', sensitive_read=False),
    ModelSpec(
        model=m.Supplier, resource='inventory.supplier', slug='inventory/suppliers', label='Supplier',
        search_fields=['name'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.PurchaseRequest, resource='inventory.purchase_request', slug='inventory/purchase-requests', label='PurchaseRequest',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['SUBMITTED'], 'SUBMITTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['ORDERED'], 'ORDERED': ['RECEIVED'], 'RECEIVED': [], 'REJECTED': ['DRAFT']}, workflow_field='state',
        actions={'submit': {'to': 'SUBMITTED', 'perm': 'update'}, 'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'order': {'to': 'ORDERED', 'perm': 'approve'}, 'receive': {'to': 'RECEIVED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='number', sensitive_read=False),
]
