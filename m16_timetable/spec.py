# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.TimetablePeriod, resource='timetable.timetable_period', slug='timetable/timetable-periods', label='TimetablePeriod',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.TimetableVersion, resource='timetable.timetable_version', slug='timetable/timetable-versions', label='TimetableVersion',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['APPROVED'], 'APPROVED': ['PUBLISHED', 'DRAFT'], 'PUBLISHED': ['SUPERSEDED'], 'SUPERSEDED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'publish': {'to': 'PUBLISHED', 'perm': 'approve'}}, tabs={'slots': {'model': 'm16_timetable.TimetableSlot', 'fk': 'version'}}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.TimetableSlot, resource='timetable.timetable_slot', slug='timetable/timetable-slots', label='TimetableSlot',
        search_fields=[], filter_fields=['version', 'weekday', 'school_class', 'teacher', 'room'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='teacher__account', title_field='version', sensitive_read=False),
    ModelSpec(
        model=m.Substitution, resource='timetable.substitution', slug='timetable/substitutions', label='Substitution',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='slot', sensitive_read=False),
    ModelSpec(
        model=m.TimetableTemplate, resource='timetable.timetable_template', slug='timetable/timetable-templates', label='TimetableTemplate',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
]
