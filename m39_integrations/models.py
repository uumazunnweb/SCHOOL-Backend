from django.db import models

from core.models import BaseModel

from .gen_models import *  # noqa: F401,F403  (ApiKey, WebhookEndpoint)


class OutboxEvent(BaseModel):
    """Transactional outbox / internal event bus. Platform-level table (school_id nullable)."""
    name = models.CharField(max_length=120, db_index=True)
    school_id = models.UUIDField(null=True, blank=True, db_index=True)
    payload = models.JSONField(default=dict)
    dispatched_at = models.DateTimeField(null=True, blank=True, db_index=True)


class WebhookDelivery(BaseModel):
    endpoint_id = models.UUIDField(db_index=True)
    school_id = models.UUIDField(db_index=True)
    event = models.ForeignKey(OutboxEvent, on_delete=models.CASCADE, related_name="deliveries")
    status = models.CharField(max_length=10, default="PENDING", db_index=True)  # PENDING|SENT|FAILED
    attempts = models.PositiveSmallIntegerField(default=0)
    response_code = models.PositiveSmallIntegerField(null=True, blank=True)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    error = models.CharField(max_length=300, blank=True)
