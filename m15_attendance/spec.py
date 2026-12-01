# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.AttendanceSession, resource='attendance.attendance_session', slug='attendance/attendance-sessions', label='AttendanceSession',
        search_fields=[], filter_fields=['kind', 'school_class', 'lesson', 'date', 'state'],
        sensitive={}, workflow={'OPEN': ['SUBMITTED'], 'SUBMITTED': ['LOCKED', 'OPEN'], 'LOCKED': []}, workflow_field='state',
        actions={'submit': {'to': 'SUBMITTED', 'perm': 'update'}, 'lock': {'to': 'LOCKED', 'perm': 'approve'}}, tabs={'records': {'model': 'm15_attendance.AttendanceRecord', 'fk': 'session'}}, stats={'open': {'state': 'OPEN'}, 'submitted': {'state': 'SUBMITTED'}}, sync=True,
        scope_field='taken_by', title_field='date', sensitive_read=False),
    ModelSpec(
        model=m.AttendanceRecord, resource='attendance.attendance_record', slug='attendance/attendance-records', label='AttendanceRecord',
        search_fields=[], filter_fields=['session', 'student', 'staff', 'date', 'status_code'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=True,
        scope_field='student__account', title_field='date', sensitive_read=False),
    ModelSpec(
        model=m.AttendanceAlert, resource='attendance.attendance_alert', slug='attendance/attendance-alerts', label='AttendanceAlert',
        search_fields=[], filter_fields=['student', 'state', 'kind'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
]
