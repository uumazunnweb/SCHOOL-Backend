# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Campus, resource='foundation.campus', slug='foundation/campuses', label='Campus',
        search_fields=['name', 'code'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.AcademicSession, resource='foundation.academic_session', slug='foundation/academic-sessions', label='AcademicSession',
        search_fields=['name'], filter_fields=['is_current'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Term, resource='foundation.term', slug='foundation/terms', label='Term',
        search_fields=['name'], filter_fields=['session', 'is_current'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'holidays': {'model': 'm06_foundation.Holiday', 'fk': 'term'}}, stats={}, sync=False,
        scope_field='created_by', title_field='session', sensitive_read=False),
    ModelSpec(
        model=m.Holiday, resource='foundation.holiday', slug='foundation/holidays', label='Holiday',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='term', sensitive_read=False),
    ModelSpec(
        model=m.Level, resource='foundation.level', slug='foundation/levels', label='Level',
        search_fields=['name'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Department, resource='foundation.department', slug='foundation/departments', label='Department',
        search_fields=['name', 'code'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.House, resource='foundation.house', slug='foundation/houses', label='House',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Building, resource='foundation.building', slug='foundation/buildings', label='Building',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Room, resource='foundation.room', slug='foundation/rooms', label='Room',
        search_fields=['name'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.CalendarEntry, resource='foundation.calendar_entry', slug='foundation/calendar-entries', label='CalendarEntry',
        search_fields=['title'], filter_fields=['kind'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.GradingSystem, resource='foundation.grading_system', slug='foundation/grading-systems', label='GradingSystem',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.AttendanceRule, resource='foundation.attendance_rule', slug='foundation/attendance-rules', label='AttendanceRule',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.PromotionRule, resource='foundation.promotion_rule', slug='foundation/promotion-rules', label='PromotionRule',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.FeeRule, resource='foundation.fee_rule', slug='foundation/fee-rules', label='FeeRule',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ApprovalRule, resource='foundation.approval_rule', slug='foundation/approval-rules', label='ApprovalRule',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.CustomField, resource='foundation.custom_field', slug='foundation/custom-fields', label='CustomField',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.CustomStatus, resource='foundation.custom_status', slug='foundation/custom-statuses', label='CustomStatus',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='resource', sensitive_read=False),
    ModelSpec(
        model=m.MigrationJob, resource='foundation.migration_job', slug='foundation/migration-jobs', label='MigrationJob',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'UPLOADED': ['MAPPED', 'FAILED'], 'MAPPED': ['VALIDATED', 'FAILED'], 'VALIDATED': ['PREVIEWED', 'MAPPED', 'FAILED'], 'PREVIEWED': ['CONFIRMED', 'MAPPED'], 'CONFIRMED': ['IMPORTED', 'FAILED'], 'IMPORTED': [], 'FAILED': ['UPLOADED']}, workflow_field='state',
        actions={'confirm': {'to': 'CONFIRMED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='source', sensitive_read=False),
    ModelSpec(
        model=m.SchoolGroupLink, resource='foundation.school_group_link', slug='foundation/school-group-links', label='SchoolGroupLink',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
]
