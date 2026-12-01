from django.conf import settings
from django.db import models

from core.models import BaseModel


class Plan(BaseModel):
    key = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    price_kobo = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="NGN")
    interval = models.CharField(max_length=10, default="term")
    features = models.JSONField(default=dict, blank=True)   # {"ai": true, "transport": true}
    limits = models.JSONField(default=dict, blank=True)     # {"students": 500}
    active = models.BooleanField(default=True)


class SchoolSubscription(BaseModel):
    STATUS = [("TRIAL", "Trial"), ("ACTIVE", "Active"), ("PAST_DUE", "Past due"), ("CANCELLED", "Cancelled")]
    school = models.OneToOneField("m03_school_registration.School", on_delete=models.CASCADE, related_name="subscription")
    plan = models.ForeignKey(Plan, null=True, on_delete=models.SET_NULL, related_name="subscriptions")
    status = models.CharField(max_length=10, choices=STATUS, default="TRIAL")
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)


class FeatureFlag(BaseModel):
    key = models.CharField(max_length=60, unique=True)
    description = models.CharField(max_length=200, blank=True)
    default_enabled = models.BooleanField(default=False)


class SchoolFeatureFlag(BaseModel):
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="feature_flags")
    key = models.CharField(max_length=60)
    enabled = models.BooleanField(default=True)

    class Meta:
        unique_together = [("school", "key")]


class PlatformInvoice(BaseModel):
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="platform_invoices")
    number = models.CharField(max_length=40, unique=True)
    amount_kobo = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="NGN")
    status = models.CharField(max_length=10, default="UNPAID")
    due_date = models.DateField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=300, blank=True)


class SupportAccess(BaseModel):
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="support_accesses")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    reason = models.TextField()
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)


class SupportTicket(BaseModel):
    school = models.ForeignKey("m03_school_registration.School", null=True, on_delete=models.SET_NULL, related_name="+")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    subject = models.CharField(max_length=200)
    body = models.TextField()
    status = models.CharField(max_length=12, default="OPEN")
    owner_reply = models.TextField(blank=True)


class PlatformAnnouncement(BaseModel):
    title = models.CharField(max_length=200)
    body = models.TextField()
    audience = models.CharField(max_length=30, default="all")  # all|school_admins|teachers
    publish_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")


class MemberNote(BaseModel):
    account = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owner_notes")
    note = models.TextField()
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")


class MergeRecord(BaseModel):
    primary = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    secondary = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    snapshot = models.JSONField(default=dict)
    status = models.CharField(max_length=10, default="MERGED")  # MERGED|REVERSED
    reversible_until = models.DateTimeField()
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
