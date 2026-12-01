# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.StudentGuardian, resource='family.student_guardian', slug='family/student-guardians', label='StudentGuardian',
        search_fields=['relationship'], filter_fields=['student', 'state', 'guardian_account'],
        sensitive={}, workflow={'PENDING': ['LINKED', 'REJECTED'], 'LINKED': ['REMOVED'], 'REJECTED': ['PENDING'], 'REMOVED': ['PENDING']}, workflow_field='state',
        actions={'approve': {'to': 'LINKED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'remove': {'to': 'REMOVED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='guardian_account', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.LinkRequest, resource='family.link_request', slug='family/link-requests', label='LinkRequest',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'SUBMITTED': ['OTP_VERIFIED', 'MATCHED', 'NEEDS_SCHOOL_REVIEW', 'REJECTED'], 'OTP_VERIFIED': ['MATCHED', 'NEEDS_SCHOOL_REVIEW'], 'MATCHED': ['NEEDS_SCHOOL_REVIEW', 'APPROVED'], 'NEEDS_SCHOOL_REVIEW': ['APPROVED', 'REJECTED'], 'APPROVED': [], 'REJECTED': ['SUBMITTED']}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.FamilyLinkToken, resource='family.family_link_token', slug='family/family-link-tokens', label='FamilyLinkToken',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.LinkHistory, resource='family.link_history', slug='family/link-histories', label='LinkHistory',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.RelationshipDispute, resource='family.relationship_dispute', slug='family/relationship-disputes', label='RelationshipDispute',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'OPEN': ['UNDER_REVIEW'], 'UNDER_REVIEW': ['RESOLVED'], 'RESOLVED': []}, workflow_field='state',
        actions={'resolve': {'to': 'RESOLVED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.PortalAccess, resource='family.portal_access', slug='family/portal-accesses', label='PortalAccess',
        search_fields=['reason'], filter_fields=['level', 'account'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='account', sensitive_read=False),
    ModelSpec(
        model=m.PortalAccessEvent, resource='family.portal_access_event', slug='family/portal-access-events', label='PortalAccessEvent',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='access', sensitive_read=False),
    ModelSpec(
        model=m.PortalSettings, resource='family.portal_settings', slug='family/portal-settingses', label='PortalSettings',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='portal_on', sensitive_read=False),
]
