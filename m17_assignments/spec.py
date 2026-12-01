# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Assignment, resource='assignments.assignment', slug='assignments/assignments', label='Assignment',
        search_fields=['title'], filter_fields=['school_class', 'subject', 'teacher', 'state'],
        sensitive={}, workflow={'DRAFT': ['PUBLISHED'], 'PUBLISHED': ['CLOSED'], 'CLOSED': ['PUBLISHED']}, workflow_field='state',
        actions={'publish': {'to': 'PUBLISHED', 'perm': 'update'}, 'close': {'to': 'CLOSED', 'perm': 'update'}}, tabs={'submissions': {'model': 'm17_assignments.Submission', 'fk': 'assignment'}}, stats={'published': {'state': 'PUBLISHED'}, 'drafts': {'state': 'DRAFT'}}, sync=True,
        scope_field='teacher__account', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.AssignmentTarget, resource='assignments.assignment_target', slug='assignments/assignment-targets', label='AssignmentTarget',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='assignment', sensitive_read=False),
    ModelSpec(
        model=m.Submission, resource='assignments.submission', slug='assignments/submissions', label='Submission',
        search_fields=[], filter_fields=['assignment', 'student', 'state'],
        sensitive={}, workflow={'NOT_SUBMITTED': ['SUBMITTED'], 'SUBMITTED': ['MARKED', 'RESUBMIT'], 'MARKED': ['RETURNED', 'SUBMITTED'], 'RETURNED': ['RESUBMIT'], 'RESUBMIT': ['SUBMITTED']}, workflow_field='state',
        actions={'mark': {'to': 'MARKED', 'perm': 'update'}, 'return': {'to': 'RETURNED', 'perm': 'update'}}, tabs={}, stats={}, sync=True,
        scope_field='student__account', title_field='assignment', sensitive_read=False),
]
