# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.DocumentType, resource='documents.document_type', slug='documents/document-types', label='DocumentType',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Document, resource='documents.document', slug='documents/documents', label='Document',
        search_fields=['number', 'title'], filter_fields=['doc_type', 'owner_kind', 'student', 'staff', 'state', 'sensitivity'],
        sensitive={}, workflow={'PENDING': ['VERIFIED', 'REJECTED', 'NEEDS_UPDATE'], 'VERIFIED': ['EXPIRED', 'NEEDS_UPDATE', 'ARCHIVED_DOC'], 'REJECTED': ['PENDING'], 'EXPIRED': ['PENDING', 'ARCHIVED_DOC'], 'NEEDS_UPDATE': ['PENDING'], 'ARCHIVED_DOC': []}, workflow_field='state',
        actions={'verify': {'to': 'VERIFIED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'archive': {'to': 'ARCHIVED_DOC', 'perm': 'update'}}, tabs={'versions': {'model': 'm26_documents.Document', 'fk': 'supersedes'}, 'shares': {'model': 'm26_documents.DocumentShare', 'fk': 'document'}}, stats={'pending_verification': {'state': 'PENDING'}, 'verified': {'state': 'VERIFIED'}, 'expired': {'state': 'EXPIRED'}}, sync=False,
        scope_field='student__account', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.DocumentShare, resource='documents.document_share', slug='documents/document-shares', label='DocumentShare',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='document', sensitive_read=False),
    ModelSpec(
        model=m.DigitalForm, resource='documents.digital_form', slug='documents/digital-forms', label='DigitalForm',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['PUBLISHED'], 'PUBLISHED': ['CLOSED'], 'CLOSED': ['PUBLISHED']}, workflow_field='state',
        actions={'publish': {'to': 'PUBLISHED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.FormSubmission, resource='documents.form_submission', slug='documents/form-submissions', label='FormSubmission',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='submitter', title_field='form', sensitive_read=False),
    ModelSpec(
        model=m.Signature, resource='documents.signature', slug='documents/signatures', label='Signature',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='signer', sensitive_read=False),
    ModelSpec(
        model=m.RetentionRule, resource='documents.retention_rule', slug='documents/retention-rules', label='RetentionRule',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='doc_type', sensitive_read=False),
]
