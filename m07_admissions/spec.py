# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.AdmissionApplication, resource='admissions.admission_application', slug='admissions/admission-applications', label='AdmissionApplication',
        search_fields=['application_no', 'first_name', 'last_name', 'parent_phone'], filter_fields=['state', 'class_applied', 'session'],
        sensitive={}, workflow={'SUBMITTED': ['VALIDATED', 'REJECTED'], 'VALIDATED': ['DUPLICATE_REVIEW', 'SCREENING', 'REJECTED'], 'DUPLICATE_REVIEW': ['SCREENING', 'REJECTED'], 'SCREENING': ['APPROVED', 'REJECTED'], 'APPROVED': ['ENROLLED'], 'REJECTED': ['SUBMITTED'], 'ENROLLED': []}, workflow_field='state',
        actions={'validate': {'to': 'VALIDATED', 'perm': 'update'}, 'screen': {'to': 'SCREENING', 'perm': 'update'}, 'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={'screening': {'model': 'm07_admissions.ScreeningResult', 'fk': 'application'}, 'interviews': {'model': 'm07_admissions.Interview', 'fk': 'application'}}, stats={'pending_review': {'state': 'VALIDATED'}, 'approved': {'state': 'APPROVED'}, 'screening': {'state': 'SCREENING'}}, sync=False,
        scope_field='created_by', title_field='application_no', sensitive_read=False),
    ModelSpec(
        model=m.EntranceExam, resource='admissions.entrance_exam', slug='admissions/entrance-exams', label='EntranceExam',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ScreeningResult, resource='admissions.screening_result', slug='admissions/screening-results', label='ScreeningResult',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='application', sensitive_read=False),
    ModelSpec(
        model=m.Interview, resource='admissions.interview', slug='admissions/interviews', label='Interview',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='application', sensitive_read=False),
]
