import uuid

from django.conf import settings
from django.db import models

from core.models import BaseModel

from .gen_models import *  # noqa: F401,F403  (NotificationTemplate, AutomationRule, AutomationRun)


class Notification(BaseModel):
    """Account-level inbox. Distinct from Alert (needs action), Task (assigned work) and Insight (pattern)."""
    account = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    school_id = models.UUIDField(null=True, blank=True, db_index=True)
    kind = models.CharField(max_length=60, db_index=True)
    title = models.CharField(max_length=300)
    body = models.TextField(blank=True)
    data = models.JSONField(default=dict, blank=True)
    priority = models.CharField(max_length=10, default="INFO")  # URGENT | IMPORTANT | INFO | COMPLETED
    read_at = models.DateTimeField(null=True, blank=True)
    delivery_status = models.CharField(max_length=10, default="PENDING", db_index=True)  # PENDING|SENT|FAILED|DIGEST
    channels = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-created_at"]


class NotificationPreference(BaseModel):
    account = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    school_id = models.UUIDField(null=True, blank=True)
    push = models.BooleanField(default=True)
    sms = models.BooleanField(default=False)
    email = models.BooleanField(default=False)
    whatsapp = models.BooleanField(default=False)
    digest = models.CharField(max_length=10, default="IMMEDIATE")  # IMMEDIATE|DAILY|WEEKLY

    class Meta:
        unique_together = [("account", "school_id")]


class DeliveryLog(BaseModel):
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name="deliveries")
    channel = models.CharField(max_length=12)
    status = models.CharField(max_length=10)  # SENT|FAILED|SKIPPED
    provider_ref = models.CharField(max_length=120, blank=True)
    error = models.CharField(max_length=300, blank=True)
    attempts = models.PositiveSmallIntegerField(default=1)
