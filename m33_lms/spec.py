# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Course, resource='lms.course', slug='lms/courses', label='Course',
        search_fields=['title'], filter_fields=['subject', 'school_class', 'state'],
        sensitive={}, workflow={'DRAFT': ['PUBLISHED'], 'PUBLISHED': ['ARCHIVED_COURSE', 'DRAFT'], 'ARCHIVED_COURSE': []}, workflow_field='state',
        actions={'publish': {'to': 'PUBLISHED', 'perm': 'update'}, 'archive': {'to': 'ARCHIVED_COURSE', 'perm': 'update'}}, tabs={'modules': {'model': 'm33_lms.CourseModule', 'fk': 'course'}, 'enrolments': {'model': 'm33_lms.CourseEnrolment', 'fk': 'course'}, 'quizzes': {'model': 'm33_lms.Quiz', 'fk': 'course'}, 'live': {'model': 'm33_lms.LiveClass', 'fk': 'course'}}, stats={'published': {'state': 'PUBLISHED'}, 'drafts': {'state': 'DRAFT'}}, sync=False,
        scope_field='created_by', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.CourseModule, resource='lms.course_module', slug='lms/course-modules', label='CourseModule',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'lessons': {'model': 'm33_lms.LmsLesson', 'fk': 'module'}}, stats={}, sync=False,
        scope_field='created_by', title_field='course', sensitive_read=False),
    ModelSpec(
        model=m.LmsLesson, resource='lms.lms_lesson', slug='lms/lms-lessons', label='LmsLesson',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='module', sensitive_read=False),
    ModelSpec(
        model=m.ContentVersion, resource='lms.content_version', slug='lms/content-versions', label='ContentVersion',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='lesson', sensitive_read=False),
    ModelSpec(
        model=m.CourseEnrolment, resource='lms.course_enrolment', slug='lms/course-enrolments', label='CourseEnrolment',
        search_fields=[], filter_fields=['course', 'student', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='course', sensitive_read=False),
    ModelSpec(
        model=m.LessonProgress, resource='lms.lesson_progress', slug='lms/lesson-progresses', label='LessonProgress',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=True,
        scope_field='created_by', title_field='enrolment', sensitive_read=False),
    ModelSpec(
        model=m.Quiz, resource='lms.quiz', slug='lms/quizs', label='Quiz',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['PUBLISHED'], 'PUBLISHED': ['CLOSED'], 'CLOSED': []}, workflow_field='state',
        actions={'publish': {'to': 'PUBLISHED', 'perm': 'update'}}, tabs={'questions': {'model': 'm33_lms.QuizQuestion', 'fk': 'quiz'}}, stats={}, sync=False,
        scope_field='created_by', title_field='course', sensitive_read=False),
    ModelSpec(
        model=m.QuizQuestion, resource='lms.quiz_question', slug='lms/quiz-questions', label='QuizQuestion',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='quiz', sensitive_read=False),
    ModelSpec(
        model=m.QuizAttempt, resource='lms.quiz_attempt', slug='lms/quiz-attempts', label='QuizAttempt',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=True,
        scope_field='student__account', title_field='quiz', sensitive_read=False),
    ModelSpec(
        model=m.LiveClass, resource='lms.live_class', slug='lms/live-classes', label='LiveClass',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='course', sensitive_read=False),
    ModelSpec(
        model=m.CourseCertificate, resource='lms.course_certificate', slug='lms/course-certificates', label='CourseCertificate',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='enrolment', sensitive_read=False),
    ModelSpec(
        model=m.OfflinePackage, resource='lms.offline_package', slug='lms/offline-packages', label='OfflinePackage',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='course', sensitive_read=False),
]
