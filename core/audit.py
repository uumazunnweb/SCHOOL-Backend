"""Append-only audit. Corrections are new events. Immutability enforced in Python AND by DB triggers
(installed in post_migrate, see core/apps.py)."""
import uuid

from django.conf import settings
from django.db import models

from .context import get_ctx


class AppendOnlyError(Exception):
    pass


class AppendOnlyQuerySet(models.QuerySet):
    def update(self, **kw):
        raise AppendOnlyError("audit events are append-only")

    def delete(self):
        raise AppendOnlyError("audit events are append-only")

    def bulk_update(self, *a, **k):
        raise AppendOnlyError("audit events are append-only")


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scope = models.CharField(max_length=10, default="school", db_index=True)  # school | platform
    school_id = models.UUIDField(null=True, blank=True, db_index=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    actor_label = models.CharField(max_length=200, blank=True)
    action = models.CharField(max_length=80, db_index=True)
    resource_type = models.CharField(max_length=80, blank=True, db_index=True)
    resource_id = models.CharField(max_length=64, blank=True, db_index=True)
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    reason = models.TextField(blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    device = models.CharField(max_length=255, blank=True)
    request_id = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = AppendOnlyQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["school_id", "-created_at"])]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise AppendOnlyError("audit events cannot be modified")
        super().save(*args, **kwargs)

    def delete(self, *a, **k):
        raise AppendOnlyError("audit events cannot be deleted")


def _json_safe(v):
    import json

    from django.core.serializers.json import DjangoJSONEncoder
    return None if v is None else json.loads(json.dumps(v, cls=DjangoJSONEncoder, default=str))


def audit(action, *, actor=None, school=None, obj=None, before=None, after=None, reason="",
          scope=None, resource_type=None, resource_id=None):
    ctx = get_ctx()
    school_id = getattr(school, "pk", school)
    actor_obj = actor if getattr(actor, "pk", None) else None
    return AuditEvent.objects.create(
        scope=scope or ("school" if school_id else "platform"),
        school_id=school_id,
        actor=actor_obj,
        actor_label=(getattr(actor_obj, "member_number", "") or ("system" if actor is None else str(actor)))[:200],
        action=action,
        resource_type=resource_type or (obj.__class__.__name__ if obj is not None else ""),
        resource_id=str(resource_id or (getattr(obj, "pk", "") if obj is not None else "")),
        before=_json_safe(before), after=_json_safe(after), reason=reason or "",
        ip=ctx.get("ip"), device=(ctx.get("device") or "")[:255], request_id=ctx.get("request_id", ""),
    )


def install_audit_triggers(**kwargs):
    """DB-level immutability (PostgreSQL)."""
    from django.db import connection
    if connection.vendor != "postgresql":
        return
    table = AuditEvent._meta.db_table
    with connection.cursor() as cur:
        cur.execute(f"""
            CREATE OR REPLACE FUNCTION audit_immutable() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'audit events are append-only'; END; $$ LANGUAGE plpgsql;
            DROP TRIGGER IF EXISTS audit_no_update ON {table};
            DROP TRIGGER IF EXISTS audit_no_delete ON {table};
            CREATE TRIGGER audit_no_update BEFORE UPDATE ON {table} FOR EACH ROW EXECUTE FUNCTION audit_immutable();
            CREATE TRIGGER audit_no_delete BEFORE DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION audit_immutable();
        """)
