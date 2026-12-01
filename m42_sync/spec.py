# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.SyncDevice, resource='sync.sync_device', slug='sync/sync-devices', label='SyncDevice',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='account', sensitive_read=False),
    ModelSpec(
        model=m.SyncMutation, resource='sync.sync_mutation', slug='sync/sync-mutations', label='SyncMutation',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='device', sensitive_read=False),
]
