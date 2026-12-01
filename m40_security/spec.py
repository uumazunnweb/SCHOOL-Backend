# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.RetentionPolicy, resource='security.retention_policy', slug='security/retention-policies', label='RetentionPolicy',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='resource', sensitive_read=False),
    ModelSpec(
        model=m.DataExportRequest, resource='security.data_export_request', slug='security/data-export-requests', label='DataExportRequest',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['READY'], 'READY': [], 'REJECTED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
]
