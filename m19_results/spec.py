# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.ResultRule, resource='results.result_rule', slug='results/result-rules', label='ResultRule',
        search_fields=['name'], filter_fields=['level', 'subject', 'is_active'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ReportComment, resource='results.report_comment', slug='results/report-comments', label='ReportComment',
        search_fields=[], filter_fields=['student', 'term', 'kind', 'state'],
        sensitive={}, workflow={'DRAFT': ['APPROVED'], 'APPROVED': ['DRAFT']}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='student', sensitive_read=False),
]
