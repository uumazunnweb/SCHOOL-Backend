import uuid

from django.conf import settings
from django.db import models

from core.models import BaseModel


class School(BaseModel):
    STATUS = [("PENDING_SETUP", "Pending setup"), ("ACTIVE", "Active"), ("SUSPENDED", "Suspended"), ("ARCHIVED", "Archived")]
    TYPES = [("islamiyya", "Islamiyya"), ("conventional", "Conventional"), ("both", "Both")]
    school_number = models.CharField(max_length=40, unique=True, editable=False)
    code = models.CharField(max_length=5, unique=True, editable=False)
    name = models.CharField(max_length=200)
    school_type = models.CharField(max_length=15, choices=TYPES, default="conventional")
    level_types = models.JSONField(default=list, blank=True)
    address = models.TextField(blank=True)
    state = models.CharField(max_length=60, blank=True)
    lga = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=25, blank=True)
    email = models.EmailField(blank=True)
    registration_number = models.CharField(max_length=80, blank=True)
    logo = models.FileField(upload_to="school_logos/", null=True, blank=True)
    status = models.CharField(max_length=15, choices=STATUS, default="PENDING_SETUP", db_index=True)
    settings = models.JSONField(default=dict)  # language, currency, timezone, features
    group_id = models.UUIDField(null=True, blank=True, db_index=True)  # school group (m06)
    suspended_reason = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return f"{self.name} ({self.code})"


class SchoolApplication(BaseModel):
    STATUS = [("DRAFT", "Draft"), ("PENDING", "Pending"), ("NEEDS_INFO", "Needs info"), ("APPROVED", "Approved"),
              ("REJECTED", "Rejected")]
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="school_applications")
    school_name = models.CharField(max_length=200)
    school_type = models.CharField(max_length=15, choices=School.TYPES, default="conventional")
    level_types = models.JSONField(default=list, blank=True)
    address = models.TextField(blank=True)
    state = models.CharField(max_length=60, blank=True)
    lga = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=25, blank=True)
    email = models.EmailField(blank=True)
    registration_number = models.CharField(max_length=80, blank=True)
    logo = models.FileField(upload_to="application_logos/", null=True, blank=True)
    applicant_position = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="DRAFT", db_index=True)
    decision_reason = models.TextField(blank=True)
    info_request = models.TextField(blank=True)
    info_response = models.TextField(blank=True)
    previous = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="resubmissions")
    school = models.OneToOneField(School, null=True, blank=True, on_delete=models.SET_NULL, related_name="application")
    duplicate_hints = models.JSONField(default=list, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class ApplicationDocument(BaseModel):
    application = models.ForeignKey(SchoolApplication, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=150)
    file = models.FileField(upload_to="application_docs/")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")


class ApplicationEvent(BaseModel):
    application = models.ForeignKey(SchoolApplication, on_delete=models.CASCADE, related_name="events")
    kind = models.CharField(max_length=30)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at"]


SETUP_STEPS = ["create_school", "school_profile", "campuses", "academic_sessions", "classes_sections",
               "subjects_curriculum", "grading", "attendance", "fees", "users_roles", "documents_branding",
               "import_records", "review", "activate"]


class SetupState(BaseModel):
    school = models.OneToOneField(School, on_delete=models.CASCADE, related_name="setup")
    steps = models.JSONField(default=dict)  # {step: {"status": "PENDING|DONE|SKIPPED", "data": {}}}
    current_step = models.CharField(max_length=30, default="create_school")
    activated_at = models.DateTimeField(null=True, blank=True)
