# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Assessment, resource='assessment.assessment', slug='assessment/assessments', label='Assessment',
        search_fields=['title'], filter_fields=['school_class', 'subject', 'term', 'kind', 'state'],
        sensitive={}, workflow={'DRAFT': ['OPEN'], 'OPEN': ['SCORES_ENTERED', 'DRAFT'], 'SCORES_ENTERED': ['CLOSED', 'OPEN'], 'CLOSED': []}, workflow_field='state',
        actions={'open': {'to': 'OPEN', 'perm': 'update'}, 'close': {'to': 'CLOSED', 'perm': 'approve'}}, tabs={'scores': {'model': 'm18_assessment.ScoreEntry', 'fk': 'assessment'}}, stats={'open': {'state': 'OPEN'}, 'scores_entered': {'state': 'SCORES_ENTERED'}}, sync=True,
        scope_field='teacher__account', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.ScoreEntry, resource='assessment.score_entry', slug='assessment/score-entries', label='ScoreEntry',
        search_fields=[], filter_fields=['assessment', 'student', 'score_status'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=True,
        scope_field='student__account', title_field='raw', sensitive_read=False),
    ModelSpec(
        model=m.ExamSchedule, resource='assessment.exam_schedule', slug='assessment/exam-schedules', label='ExamSchedule',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['PUBLISHED'], 'PUBLISHED': ['CLOSED'], 'CLOSED': []}, workflow_field='state',
        actions={'publish': {'to': 'PUBLISHED', 'perm': 'approve'}}, tabs={'sittings': {'model': 'm18_assessment.ExamSitting', 'fk': 'schedule'}}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ExamSitting, resource='assessment.exam_sitting', slug='assessment/exam-sittings', label='ExamSitting',
        search_fields=[], filter_fields=['schedule', 'date', 'school_class'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='schedule', sensitive_read=False),
    ModelSpec(
        model=m.ScoreImportJob, resource='assessment.score_import_job', slug='assessment/score-import-jobs', label='ScoreImportJob',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'PROPOSED': ['CONFIRMED', 'DISCARDED'], 'CONFIRMED': [], 'DISCARDED': []}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='assessment', sensitive_read=False),
]
