# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.SeverityLevel, resource='discipline.severity_level', slug='discipline/severity-levels', label='SeverityLevel',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Case, resource='discipline.case', slug='discipline/cases', label='Case',
        search_fields=['number'], filter_fields=['student', 'kind', 'state', 'severity', 'assigned_to'],
        sensitive={'summary': 'discipline.case.view', 'facts': 'discipline.case.view'}, workflow={'REPORTED': ['RECEIVED'], 'RECEIVED': ['UNDER_REVIEW'], 'UNDER_REVIEW': ['FACTS_RECORDED'], 'FACTS_RECORDED': ['ACTION', 'SUPPORT_PLAN', 'RESOLVED'], 'ACTION': ['FOLLOW_UP', 'RESOLVED'], 'SUPPORT_PLAN': ['FOLLOW_UP', 'RESOLVED'], 'FOLLOW_UP': ['RESOLVED'], 'RESOLVED': ['CLOSED', 'FOLLOW_UP'], 'CLOSED': []}, workflow_field='state',
        actions={'receive': {'to': 'RECEIVED', 'perm': 'update'}, 'review': {'to': 'UNDER_REVIEW', 'perm': 'update'}, 'record_facts': {'to': 'FACTS_RECORDED', 'perm': 'update'}, 'action': {'to': 'ACTION', 'perm': 'approve'}, 'support_plan': {'to': 'SUPPORT_PLAN', 'perm': 'update'}, 'follow_up': {'to': 'FOLLOW_UP', 'perm': 'update'}, 'resolve': {'to': 'RESOLVED', 'perm': 'approve'}, 'close': {'to': 'CLOSED', 'perm': 'approve'}}, tabs={'notes': {'model': 'm32_discipline.CaseNote', 'fk': 'case'}, 'actions': {'model': 'm32_discipline.CaseAction', 'fk': 'case'}, 'support_plans': {'model': 'm32_discipline.SupportPlan', 'fk': 'case'}, 'follow_ups': {'model': 'm32_discipline.FollowUp', 'fk': 'case'}, 'evidence': {'model': 'm32_discipline.CaseEvidence', 'fk': 'case'}, 'appeals': {'model': 'm32_discipline.Appeal', 'fk': 'case'}}, stats={'open': {'state__in': ['REPORTED', 'RECEIVED', 'UNDER_REVIEW', 'FACTS_RECORDED', 'ACTION', 'SUPPORT_PLAN', 'FOLLOW_UP']}, 'safeguarding': {'safeguarding': True}, 'resolved': {'state': 'RESOLVED'}}, sync=False,
        scope_field='reporter', title_field='number', sensitive_read=True),
    ModelSpec(
        model=m.CaseNote, resource='discipline.case_note', slug='discipline/case-notes', label='CaseNote',
        search_fields=[], filter_fields=[],
        sensitive={'body': 'discipline.case.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='case', sensitive_read=True),
    ModelSpec(
        model=m.CaseAction, resource='discipline.case_action', slug='discipline/case-actions', label='CaseAction',
        search_fields=[], filter_fields=[],
        sensitive={'description': 'discipline.case.view'}, workflow={'PROPOSED': ['APPROVED', 'CANCELLED'], 'APPROVED': ['DONE', 'CANCELLED'], 'DONE': [], 'CANCELLED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'done': {'to': 'DONE', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='case', sensitive_read=True),
    ModelSpec(
        model=m.SupportPlan, resource='discipline.support_plan', slug='discipline/support-plans', label='SupportPlan',
        search_fields=[], filter_fields=[],
        sensitive={'goals': 'discipline.case.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='case', sensitive_read=True),
    ModelSpec(
        model=m.FollowUp, resource='discipline.follow_up', slug='discipline/follow-ups', label='FollowUp',
        search_fields=[], filter_fields=['case', 'done'],
        sensitive={'note': 'discipline.case.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='case', sensitive_read=False),
    ModelSpec(
        model=m.CaseEvidence, resource='discipline.case_evidence', slug='discipline/case-evidences', label='CaseEvidence',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='case', sensitive_read=True),
    ModelSpec(
        model=m.Appeal, resource='discipline.appeal', slug='discipline/appeals', label='Appeal',
        search_fields=[], filter_fields=[],
        sensitive={'reason': 'discipline.case.view'}, workflow={'SUBMITTED': ['UNDER_REVIEW'], 'UNDER_REVIEW': ['UPHELD', 'DISMISSED'], 'UPHELD': [], 'DISMISSED': []}, workflow_field='state',
        actions={'uphold': {'to': 'UPHELD', 'perm': 'approve'}, 'dismiss': {'to': 'DISMISSED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='case', sensitive_read=True),
    ModelSpec(
        model=m.PositivePoint, resource='discipline.positive_point', slug='discipline/positive-points', label='PositivePoint',
        search_fields=[], filter_fields=['student', 'house'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.Award, resource='discipline.award', slug='discipline/awards', label='Award',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.ParentMeeting, resource='discipline.parent_meeting', slug='discipline/parent-meetings', label='ParentMeeting',
        search_fields=[], filter_fields=[],
        sensitive={'outcome': 'discipline.case.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='case', sensitive_read=False),
]
