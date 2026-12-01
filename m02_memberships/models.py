from django.conf import settings
from django.db import models

from core.models import BaseModel, TenantModel


class Role(TenantModel):
    key = models.CharField(max_length=40)
    name = models.CharField(max_length=80)
    permissions = models.JSONField(default=dict)  # {"module.resource.action": "scope", "!deny.pattern": "school"}
    is_system = models.BooleanField(default=False)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = [("school", "key")]
        ordering = ["name"]


class Membership(BaseModel):
    STATUS = [("ACTIVE", "Active"), ("RESTRICTED", "Restricted"), ("SUSPENDED", "Suspended"), ("ARCHIVED", "Archived")]
    account = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="memberships")
    roles = models.ManyToManyField(Role, related_name="memberships", blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="ACTIVE", db_index=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    added_via = models.CharField(max_length=30, default="invitation")  # invitation|school_approval|teachers_center|vacancy|family_link
    status_reason = models.CharField(max_length=300, blank=True)

    class Meta:
        unique_together = [("account", "school")]


class Invitation(BaseModel):
    STATUS = [("PENDING", "Pending"), ("ACCEPTED", "Accepted"), ("DECLINED", "Declined"), ("EXPIRED", "Expired"),
              ("REVOKED", "Revoked")]
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="invitations")
    role_key = models.CharField(max_length=40)
    code_hash = models.CharField(max_length=64, unique=True)
    code_hint = models.CharField(max_length=8, blank=True)
    contact = models.CharField(max_length=200, blank=True)  # delivery hint only; never used to match accounts
    message = models.TextField(blank=True)
    class_ids = models.JSONField(default=list, blank=True)
    subject_ids = models.JSONField(default=list, blank=True)
    department = models.CharField(max_length=80, blank=True)
    source = models.CharField(max_length=20, default="direct")  # direct|teachers_center|vacancy
    vacancy_id = models.UUIDField(null=True, blank=True)
    target_account = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                                       related_name="targeted_invitations")
    claimed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="claimed_invitations")
    status = models.CharField(max_length=10, choices=STATUS, default="PENDING", db_index=True)
    expires_at = models.DateTimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
