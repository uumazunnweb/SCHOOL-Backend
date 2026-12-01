# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.AssetCategory, resource='assets.asset_category', slug='assets/asset-categories', label='AssetCategory',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Asset, resource='assets.asset', slug='assets/assets', label='Asset',
        search_fields=['code', 'name', 'serial_no'], filter_fields=['category', 'condition', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'maintenance': {'model': 'm30_assets.MaintenanceRequest', 'fk': 'asset'}, 'transfers': {'model': 'm30_assets.AssetTransfer', 'fk': 'asset'}, 'assignments': {'model': 'm30_assets.AssetAssignment', 'fk': 'asset'}, 'verifications': {'model': 'm30_assets.AssetVerification', 'fk': 'asset'}, 'schedules': {'model': 'm30_assets.MaintenanceSchedule', 'fk': 'asset'}}, stats={'active': {'state': 'ACTIVE'}, 'in_repair': {'state': 'IN_REPAIR'}, 'disposed': {'state': 'DISPOSED'}}, sync=False,
        scope_field='created_by', title_field='code', sensitive_read=False),
    ModelSpec(
        model=m.AssetAssignment, resource='assets.asset_assignment', slug='assets/asset-assignments', label='AssetAssignment',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='asset', sensitive_read=False),
    ModelSpec(
        model=m.AssetTransfer, resource='assets.asset_transfer', slug='assets/asset-transfers', label='AssetTransfer',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['COMPLETED'], 'REJECTED': [], 'COMPLETED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'complete': {'to': 'COMPLETED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='asset', sensitive_read=False),
    ModelSpec(
        model=m.MaintenanceSchedule, resource='assets.maintenance_schedule', slug='assets/maintenance-schedules', label='MaintenanceSchedule',
        search_fields=[], filter_fields=['asset', 'active'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='asset', sensitive_read=False),
    ModelSpec(
        model=m.MaintenanceRequest, resource='assets.maintenance_request', slug='assets/maintenance-requests', label='MaintenanceRequest',
        search_fields=[], filter_fields=['asset', 'state', 'priority'],
        sensitive={}, workflow={'REPORTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['IN_PROGRESS'], 'IN_PROGRESS': ['COMPLETED'], 'COMPLETED': [], 'REJECTED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'start': {'to': 'IN_PROGRESS', 'perm': 'update'}, 'complete': {'to': 'COMPLETED', 'perm': 'update'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={}, stats={'open': {'state__in': ['REPORTED', 'APPROVED', 'IN_PROGRESS']}}, sync=False,
        scope_field='created_by', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.AssetDisposal, resource='assets.asset_disposal', slug='assets/asset-disposals', label='AssetDisposal',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['DISPOSED'], 'REJECTED': [], 'DISPOSED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'dispose': {'to': 'DISPOSED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='asset', sensitive_read=False),
    ModelSpec(
        model=m.AssetVerification, resource='assets.asset_verification', slug='assets/asset-verifications', label='AssetVerification',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='asset', sensitive_read=False),
]
