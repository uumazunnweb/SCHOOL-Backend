# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Lesson, resource='lessons.lesson', slug='lessons/lessons', label='Lesson',
        search_fields=['notes', 'pages'], filter_fields=['school_class', 'subject', 'teacher', 'state', 'date'],
        sensitive={}, workflow={'PENDING_RECORD': ['COMPLETED', 'CANCELLED', 'RESCHEDULED'], 'SCHEDULED': ['COMPLETED', 'CANCELLED', 'RESCHEDULED'], 'COMPLETED': [], 'CANCELLED': [], 'RESCHEDULED': ['SCHEDULED', 'COMPLETED']}, workflow_field='state',
        actions={'complete': {'to': 'COMPLETED', 'perm': 'update'}, 'cancel': {'to': 'CANCELLED', 'perm': 'update'}, 'reschedule': {'to': 'RESCHEDULED', 'perm': 'update'}}, tabs={'audio': {'model': 'm13_lessons.LessonAudio', 'fk': 'lesson'}, 'attendance': {'model': 'm15_attendance.AttendanceSession', 'fk': 'lesson'}, 'assignments': {'model': 'm17_assignments.Assignment', 'fk': 'lesson'}}, stats={'completed': {'state': 'COMPLETED'}, 'pending_records': {'state': 'PENDING_RECORD'}, 'cancelled': {'state': 'CANCELLED'}}, sync=True,
        scope_field='teacher__account', title_field='date', sensitive_read=False),
    ModelSpec(
        model=m.LessonAudio, resource='lessons.lesson_audio', slug='lessons/lesson-audios', label='LessonAudio',
        search_fields=[], filter_fields=['lesson', 'purpose', 'visibility'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='lesson', sensitive_read=False),
    ModelSpec(
        model=m.LessonVoiceEntry, resource='lessons.lesson_voice_entry', slug='lessons/lesson-voice-entries', label='LessonVoiceEntry',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'PROPOSED': ['CONFIRMED', 'DISCARDED'], 'CONFIRMED': [], 'DISCARDED': []}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='transcript', sensitive_read=False),
]
