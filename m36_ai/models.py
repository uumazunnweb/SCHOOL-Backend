from django.conf import settings
from django.db import models

from core.models import TenantModel


class AIRequestLog(TenantModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    assistant = models.CharField(max_length=20, default="admin")
    input_text = models.TextField(blank=True)
    outcome = models.CharField(max_length=20, default="answer")  # answer|confirmation|clarification|unavailable|refused|error
    tools_used = models.JSONField(default=list)
    response_text = models.TextField(blank=True)


class AIPendingAction(TenantModel):
    STATES = [(s, s) for s in ("PENDING", "CONFIRMED", "CANCELLED", "EXPIRED", "FAILED")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    tool = models.CharField(max_length=60)
    args = models.JSONField(default=dict)
    summary = models.TextField()
    state = models.CharField(max_length=10, choices=STATES, default="PENDING", db_index=True)
    expires_at = models.DateTimeField()
    result = models.JSONField(default=dict, blank=True)
