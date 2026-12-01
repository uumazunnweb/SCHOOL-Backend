# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Subject, resource='curriculum.subject', slug='curriculum/subjects', label='Subject / Book',
        search_fields=['name', 'code'], filter_fields=['kind', 'department'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'chapters': {'model': 'm12_curriculum.Chapter', 'fk': 'subject'}, 'classes': {'model': 'm12_curriculum.ClassSubject', 'fk': 'subject'}, 'lessons': {'model': 'm13_lessons.Lesson', 'fk': 'subject'}, 'assessments': {'model': 'm18_assessment.Assessment', 'fk': 'subject'}}, stats={'books': {'kind': 'BOOK'}, 'subjects': {'kind': 'SUBJECT'}}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ClassSubject, resource='curriculum.class_subject', slug='curriculum/class-subjects', label='ClassSubject',
        search_fields=[], filter_fields=['school_class', 'subject', 'teacher', 'term'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='teacher__account', title_field='school_class', sensitive_read=False),
    ModelSpec(
        model=m.Chapter, resource='curriculum.chapter', slug='curriculum/chapters', label='Chapter',
        search_fields=[], filter_fields=['subject'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='subject', sensitive_read=False),
    ModelSpec(
        model=m.Topic, resource='curriculum.topic', slug='curriculum/topics', label='Topic',
        search_fields=[], filter_fields=['chapter'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='chapter', sensitive_read=False),
    ModelSpec(
        model=m.LearningObjective, resource='curriculum.learning_objective', slug='curriculum/learning-objectives', label='LearningObjective',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='topic', sensitive_read=False),
    ModelSpec(
        model=m.CurriculumProgress, resource='curriculum.curriculum_progress', slug='curriculum/curriculum-progresses', label='CurriculumProgress',
        search_fields=[], filter_fields=['class_subject', 'topic', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=True,
        scope_field='created_by', title_field='class_subject', sensitive_read=False),
    ModelSpec(
        model=m.CurriculumImport, resource='curriculum.curriculum_import', slug='curriculum/curriculum-imports', label='CurriculumImport',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='source', sensitive_read=False),
]
