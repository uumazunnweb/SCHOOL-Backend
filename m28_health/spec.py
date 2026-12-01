# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.HealthProfile, resource='health.health_profile', slug='health/health-profiles', label='HealthProfile',
        search_fields=[], filter_fields=['student'],
        sensitive={'blood_group': 'health.record.view', 'allergies': 'health.record.view', 'conditions': 'health.record.view', 'medications': 'health.record.view', 'emergency_contact': 'health.record.view', 'notes': 'health.record.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='student', sensitive_read=True),
    ModelSpec(
        model=m.ClinicVisit, resource='health.clinic_visit', slug='health/clinic-visits', label='ClinicVisit',
        search_fields=[], filter_fields=['student', 'parent_notified'],
        sensitive={'complaint': 'health.record.view', 'treatment': 'health.record.view', 'referral': 'health.record.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='student__account', title_field='student', sensitive_read=True),
    ModelSpec(
        model=m.HealthScreening, resource='health.health_screening', slug='health/health-screenings', label='HealthScreening',
        search_fields=[], filter_fields=[],
        sensitive={'result': 'health.record.view'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=True),
    ModelSpec(
        model=m.MedicalConsent, resource='health.medical_consent', slug='health/medical-consents', label='MedicalConsent',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['GIVEN', 'DECLINED'], 'GIVEN': ['WITHDRAWN'], 'DECLINED': ['GIVEN'], 'WITHDRAWN': ['GIVEN']}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.HealthIncident, resource='health.health_incident', slug='health/health-incidents', label='HealthIncident',
        search_fields=[], filter_fields=[],
        sensitive={'description': 'health.record.view'}, workflow={'REPORTED': ['ATTENDED'], 'ATTENDED': ['PARENT_NOTIFIED', 'CLOSED'], 'PARENT_NOTIFIED': ['CLOSED'], 'CLOSED': []}, workflow_field='state',
        actions={'attend': {'to': 'ATTENDED', 'perm': 'update'}, 'notify_parent': {'to': 'PARENT_NOTIFIED', 'perm': 'update'}, 'close': {'to': 'CLOSED', 'perm': 'update'}}, tabs={}, stats={'open': {'state__in': ['REPORTED', 'ATTENDED']}}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=True),
    ModelSpec(
        model=m.MedicalDocument, resource='health.medical_document', slug='health/medical-documents', label='MedicalDocument',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=True),
]
