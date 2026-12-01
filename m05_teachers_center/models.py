from django.conf import settings
from django.db import models

from core.models import BaseModel


class TeacherProfile(BaseModel):
    LISTING = [("available", "Available"), ("not_looking", "Not looking")]
    CONTACT = [("on_request", "On request"), ("invitation_only", "Invitation only")]
    account = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="teacher_profile")
    photo = models.FileField(upload_to="teacher_photos/", null=True, blank=True)
    headline = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    subjects = models.JSONField(default=list, blank=True)
    levels = models.JSONField(default=list, blank=True)
    qualifications = models.JSONField(default=list, blank=True)
    years_experience = models.PositiveSmallIntegerField(default=0)
    languages = models.JSONField(default=list, blank=True)
    state = models.CharField(max_length=60, blank=True, db_index=True)
    lga = models.CharField(max_length=80, blank=True)
    willing_to_relocate = models.BooleanField(default=False)
    availability = models.CharField(max_length=60, blank=True)
    cv = models.FileField(upload_to="teacher_cv/", null=True, blank=True)
    listing = models.CharField(max_length=12, choices=LISTING, default="not_looking", db_index=True)  # opt-in only
    contact_mode = models.CharField(max_length=16, choices=CONTACT, default="on_request")
    verified = models.BooleanField(default=False, db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    hidden_by_owner = models.BooleanField(default=False)


class TeacherDocument(BaseModel):
    profile = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=150)
    file = models.FileField(upload_to="teacher_docs/")


class TeacherAccessLog(BaseModel):
    KINDS = [("reveal_contact", "Contact revealed"), ("cv_open", "CV opened"), ("profile_view", "Viewed"),
             ("vacancy_application", "Applied")]
    profile = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name="access_logs")
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="+")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    kind = models.CharField(max_length=20, choices=KINDS)


class TeacherShortlist(BaseModel):
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="+")
    profile = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name="+")
    added_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        unique_together = [("school", "profile")]


class TeacherReport(BaseModel):
    profile = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    reason = models.TextField()
    status = models.CharField(max_length=10, default="OPEN")


class Vacancy(BaseModel):
    STATUS = [("DRAFT", "Draft"), ("PENDING_REVIEW", "Pending review"), ("OPEN", "Open"), ("CLOSED", "Closed"),
              ("FILLED", "Filled")]
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="vacancies")
    title = models.CharField(max_length=160)
    subjects = models.JSONField(default=list, blank=True)
    level = models.CharField(max_length=80, blank=True)
    positions_count = models.PositiveSmallIntegerField(default=1)
    location = models.CharField(max_length=160, blank=True)
    state = models.CharField(max_length=60, blank=True)
    lga = models.CharField(max_length=80, blank=True)
    employment_type = models.CharField(max_length=12, default="full_time")
    qualifications = models.TextField(blank=True)
    description = models.TextField(blank=True)
    salary_kobo = models.BigIntegerField(null=True, blank=True)
    salary_negotiable = models.BooleanField(default=False)
    closing_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=STATUS, default="DRAFT", db_index=True)
    hidden_by_owner = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")


class VacancyApplication(BaseModel):
    STATUS = [("APPLIED", "Applied"), ("SHORTLISTED", "Shortlisted"), ("INVITED", "Invited"), ("ACCEPTED", "Accepted"),
              ("REJECTED", "Rejected"), ("WITHDRAWN", "Withdrawn")]
    vacancy = models.ForeignKey(Vacancy, on_delete=models.CASCADE, related_name="applications")
    profile = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name="applications")
    note = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="APPLIED", db_index=True)

    class Meta:
        unique_together = [("vacancy", "profile")]
