# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.StaffRecord, resource='staff.staff_record', slug='staff/staff-records', label='StaffRecord',
        search_fields=['full_name', 'staff_no', 'position'], filter_fields=['state', 'department', 'is_teacher', 'employment_type'],
        sensitive={}, workflow={'PENDING': ['ACTIVE', 'EXITED'], 'ACTIVE': ['ON_LEAVE', 'SUSPENDED', 'EXITED'], 'ON_LEAVE': ['ACTIVE', 'EXITED'], 'SUSPENDED': ['ACTIVE', 'EXITED'], 'EXITED': []}, workflow_field='state',
        actions={'activate': {'to': 'ACTIVE', 'perm': 'approve'}, 'exit': {'to': 'EXITED', 'perm': 'approve'}, 'suspend': {'to': 'SUSPENDED', 'perm': 'approve'}}, tabs={'documents': {'model': 'm10_staff.StaffDocument', 'fk': 'staff'}, 'history': {'model': 'm10_staff.EmploymentHistory', 'fk': 'staff'}, 'leave': {'model': 'm10_staff.LeaveRequest', 'fk': 'staff'}, 'assignments': {'model': 'm10_staff.TeacherAssignment', 'fk': 'staff'}, 'reviews': {'model': 'm10_staff.PerformanceReview', 'fk': 'staff'}}, stats={'active': {'state': 'ACTIVE'}, 'pending': {'state': 'PENDING'}, 'on_leave': {'state': 'ON_LEAVE'}}, sync=False,
        scope_field='account', title_field='full_name', sensitive_read=False),
    ModelSpec(
        model=m.EmploymentHistory, resource='staff.employment_history', slug='staff/employment-histories', label='EmploymentHistory',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.StaffDocument, resource='staff.staff_document', slug='staff/staff-documents', label='StaffDocument',
        search_fields=[], filter_fields=['staff', 'doc_type', 'verified'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.LeaveType, resource='staff.leave_type', slug='staff/leave-types', label='LeaveType',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.LeaveRequest, resource='staff.leave_request', slug='staff/leave-requests', label='LeaveRequest',
        search_fields=[], filter_fields=['staff', 'state'],
        sensitive={}, workflow={'PENDING': ['APPROVED', 'REJECTED', 'CANCELLED'], 'APPROVED': ['CANCELLED'], 'REJECTED': [], 'CANCELLED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'cancel': {'to': 'CANCELLED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.LeaveBalance, resource='staff.leave_balance', slug='staff/leave-balances', label='LeaveBalance',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.TeacherAssignment, resource='staff.teacher_assignment', slug='staff/teacher-assignments', label='TeacherAssignment',
        search_fields=[], filter_fields=['staff', 'school_class', 'subject', 'term'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.SubstituteAssignment, resource='staff.substitute_assignment', slug='staff/substitute-assignments', label='SubstituteAssignment',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='original', sensitive_read=False),
    ModelSpec(
        model=m.StaffTask, resource='staff.staff_task', slug='staff/staff-tasks', label='StaffTask',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.PerformanceReview, resource='staff.performance_review', slug='staff/performance-reviews', label='PerformanceReview',
        search_fields=[], filter_fields=[],
        sensitive={'notes': 'hr.performance_review.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.CpdRecord, resource='staff.cpd_record', slug='staff/cpd-records', label='CpdRecord',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
]
