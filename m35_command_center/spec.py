# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Task, resource='command_center.task', slug='command_center/tasks', label='Task',
        search_fields=['title'], filter_fields=['assignee', 'state', 'priority', 'source'],
        sensitive={}, workflow={'OPEN': ['DONE', 'CANCELLED'], 'DONE': ['OPEN'], 'CANCELLED': []}, workflow_field='state',
        actions={'done': {'to': 'DONE', 'perm': 'update'}, 'cancel': {'to': 'CANCELLED', 'perm': 'update'}}, tabs={}, stats={'open': {'state': 'OPEN'}}, sync=False,
        scope_field='assignee', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.Alert, resource='command_center.alert', slug='command_center/alerts', label='Alert',
        search_fields=[], filter_fields=['kind', 'severity', 'state'],
        sensitive={}, workflow={'OPEN': ['ACKNOWLEDGED', 'RESOLVED'], 'ACKNOWLEDGED': ['RESOLVED'], 'RESOLVED': []}, workflow_field='state',
        actions={'acknowledge': {'to': 'ACKNOWLEDGED', 'perm': 'update'}, 'resolve': {'to': 'RESOLVED', 'perm': 'update'}}, tabs={}, stats={'open': {'state': 'OPEN'}, 'critical': {'severity': 'CRITICAL', 'state': 'OPEN'}}, sync=False,
        scope_field='created_by', title_field='kind', sensitive_read=False),
    ModelSpec(
        model=m.Insight, resource='command_center.insight', slug='command_center/insights', label='Insight',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='kind', sensitive_read=False),
    ModelSpec(
        model=m.ApprovalRequest, resource='command_center.approval_request', slug='command_center/approval-requests', label='ApprovalRequest',
        search_fields=[], filter_fields=['kind', 'state', 'requester'],
        sensitive={}, workflow={'PENDING': ['APPROVED', 'REJECTED', 'RETURNED'], 'APPROVED': [], 'REJECTED': [], 'RETURNED': ['PENDING']}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'return': {'to': 'RETURNED', 'perm': 'approve'}}, tabs={}, stats={'pending': {'state': 'PENDING'}}, sync=False,
        scope_field='created_by', title_field='kind', sensitive_read=False),
    ModelSpec(
        model=m.ExceptionItem, resource='command_center.exception_item', slug='command_center/exception-items', label='ExceptionItem',
        search_fields=[], filter_fields=['kind', 'state'],
        sensitive={}, workflow={'OPEN': ['RESOLVED', 'IGNORED'], 'RESOLVED': [], 'IGNORED': ['OPEN']}, workflow_field='state',
        actions={'resolve': {'to': 'RESOLVED', 'perm': 'update'}, 'ignore': {'to': 'IGNORED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='kind', sensitive_read=False),
    ModelSpec(
        model=m.DailyBriefing, resource='command_center.daily_briefing', slug='command_center/daily-briefings', label='DailyBriefing',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='date', sensitive_read=False),
]
