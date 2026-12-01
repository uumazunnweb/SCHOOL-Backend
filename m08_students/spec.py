# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Student, resource='students.student', slug='students/students', label='Student',
        search_fields=['first_name', 'last_name', 'student_id', 'admission_no'], filter_fields=['lifecycle', 'current_class', 'gender'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'enrollments': {'model': 'm08_students.Enrollment', 'fk': 'student'}, 'attendance': {'model': 'm15_attendance.AttendanceRecord', 'fk': 'student'}, 'results': {'model': 'm19_results.SubjectResult', 'fk': 'student'}, 'fees': {'model': 'm21_fees.Invoice', 'fk': 'student'}, 'documents': {'model': 'm26_documents.Document', 'fk': 'student'}, 'hifz': {'model': 'm14_hifz.HifzRecord', 'fk': 'student'}, 'timeline': {'model': 'm08_students.StudentTimelineEvent', 'fk': 'student'}, 'guardians': {'model': 'm09_family.StudentGuardian', 'fk': 'student'}, 'cases_count': {'model': 'm32_discipline.Case', 'fk': 'student'}, 'assignments': {'model': 'm17_assignments.Submission', 'fk': 'student'}, 'library': {'model': 'm29_library.LibraryMember', 'fk': 'student'}}, stats={'enrolled': {'lifecycle': 'ENROLLED'}, 'suspended': {'lifecycle': 'SUSPENDED'}, 'graduated': {'lifecycle': 'GRADUATED'}, 'medical_alerts': {'has_medical_alert': True}}, sync=False,
        scope_field='account', title_field='student_id', sensitive_read=False),
    ModelSpec(
        model=m.Enrollment, resource='students.enrollment', slug='students/enrollments', label='Enrollment',
        search_fields=[], filter_fields=['student', 'session', 'school_class', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.StudentTransfer, resource='students.student_transfer', slug='students/student-transfers', label='StudentTransfer',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['CLEARANCE', 'REJECTED'], 'CLEARANCE': ['APPROVED', 'REJECTED'], 'APPROVED': ['COMPLETED'], 'REJECTED': [], 'COMPLETED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'complete': {'to': 'COMPLETED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.StudentTimelineEvent, resource='students.student_timeline_event', slug='students/student-timeline-events', label='StudentTimelineEvent',
        search_fields=[], filter_fields=['student', 'kind'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.DuplicateStudentSuspect, resource='students.duplicate_student_suspect', slug='students/duplicate-student-suspects', label='DuplicateStudentSuspect',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'OPEN': ['CONFIRMED_DUPLICATE', 'DISMISSED'], 'CONFIRMED_DUPLICATE': [], 'DISMISSED': []}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student_a', sensitive_read=False),
    ModelSpec(
        model=m.StudentSuspension, resource='students.student_suspension', slug='students/student-suspensions', label='StudentSuspension',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'PROPOSED': ['APPROVED', 'REVOKED'], 'APPROVED': ['ACTIVE', 'REVOKED'], 'ACTIVE': ['ENDED', 'REVOKED'], 'ENDED': [], 'REVOKED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'activate': {'to': 'ACTIVE', 'perm': 'approve'}, 'end': {'to': 'ENDED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.GraduationRecord, resource='students.graduation_record', slug='students/graduation-records', label='GraduationRecord',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
]
