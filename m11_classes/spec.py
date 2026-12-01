# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.SchoolClass, resource='classes.school_class', slug='classes/school-classes', label='Class',
        search_fields=['name', 'section'], filter_fields=['level', 'session', 'campus', 'class_teacher'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'students': {'model': 'm08_students.Student', 'fk': 'current_class'}, 'subjects': {'model': 'm12_curriculum.ClassSubject', 'fk': 'school_class'}, 'lessons': {'model': 'm13_lessons.Lesson', 'fk': 'school_class'}, 'timetable': {'model': 'm16_timetable.TimetableSlot', 'fk': 'school_class'}, 'assignments': {'model': 'm17_assignments.Assignment', 'fk': 'school_class'}, 'assessments': {'model': 'm18_assessment.Assessment', 'fk': 'school_class'}, 'results': {'model': 'm19_results.ResultSheet', 'fk': 'school_class'}}, stats={'without_teacher': {'class_teacher__isnull': True}}, sync=False,
        scope_field='class_teacher__account', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ClassGroup, resource='classes.class_group', slug='classes/class-groups', label='ClassGroup',
        search_fields=['name', 'purpose'], filter_fields=['kind', 'teacher'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'members': {'model': 'm11_classes.GroupMember', 'fk': 'group'}}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.GroupMember, resource='classes.group_member', slug='classes/group-members', label='GroupMember',
        search_fields=[], filter_fields=['group', 'student'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='group', sensitive_read=False),
]
