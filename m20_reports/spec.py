# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.ReportTemplate, resource='reports.report_template', slug='reports/report-templates', label='ReportTemplate',
        search_fields=[], filter_fields=['kind', 'is_default'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ReportCard, resource='reports.report_card', slug='reports/report-cards', label='ReportCard',
        search_fields=[], filter_fields=['student', 'term', 'school_class', 'state'],
        sensitive={}, workflow={'DRAFT': ['APPROVED'], 'APPROVED': ['PUBLISHED', 'DRAFT'], 'PUBLISHED': ['REVISED'], 'REVISED': ['APPROVED']}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'publish': {'to': 'PUBLISHED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.Transcript, resource='reports.transcript', slug='reports/transcripts', label='Transcript',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['ISSUED'], 'ISSUED': ['REVOKED'], 'REVOKED': []}, workflow_field='state',
        actions={'issue': {'to': 'ISSUED', 'perm': 'approve'}, 'revoke': {'to': 'REVOKED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.Certificate, resource='reports.certificate', slug='reports/certificates', label='Certificate',
        search_fields=[], filter_fields=['kind', 'student', 'state'],
        sensitive={}, workflow={'ISSUED': ['REVOKED'], 'REVOKED': []}, workflow_field='state',
        actions={'revoke': {'to': 'REVOKED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.BulkDocumentJob, resource='reports.bulk_document_job', slug='reports/bulk-document-jobs', label='BulkDocumentJob',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='kind', sensitive_read=False),
]
