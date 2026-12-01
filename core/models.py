import uuid

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from .tenancy import TenantManager, current_school_id

STATUS_CHOICES = [("ACTIVE", "Active"), ("RESTRICTED", "Restricted"), ("SUSPENDED", "Suspended"), ("ARCHIVED", "Archived")]


class BaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class TenantModel(BaseModel):
    """Every school-owned table. `school` is mandatory; `objects` is tenant scoped and fail-closed."""
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE", db_index=True)
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+", editable=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    objects = TenantManager()
    all_tenants = models.Manager()

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self._state.adding:
            if not self.school_id:
                sid = current_school_id()
                if sid:
                    self.school_id = sid
        else:
            self.version = (self.version or 0) + 1
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = list(set(kwargs["update_fields"]) | {"version", "updated_at"})
        super().save(*args, **kwargs)

    def archive(self, user=None, reason=""):
        from .audit import audit
        before = {"status": self.status}
        self.status = "ARCHIVED"
        self.archived_at = timezone.now()
        self.save(update_fields=["status", "archived_at"])
        audit("record.archived", actor=user, school=self.school_id, obj=self, before=before,
              after={"status": "ARCHIVED"}, reason=reason)

    def restore(self, user=None, reason=""):
        from .audit import audit
        self.status = "ACTIVE"
        self.archived_at = None
        self.save(update_fields=["status", "archived_at"])
        audit("record.restored", actor=user, school=self.school_id, obj=self, reason=reason)


class NumberFormat(models.Model):
    """Per-school configurable number format, e.g. {CODE}/ADM/{YYYY}/{SEQ}."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="+")
    key = models.CharField(max_length=40)
    pattern = models.CharField(max_length=120)
    padding = models.PositiveSmallIntegerField(default=6)
    reset_yearly = models.BooleanField(default=True)

    class Meta:
        unique_together = [("school", "key")]


class NumberCounter(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey("m03_school_registration.School", on_delete=models.CASCADE, related_name="+")
    key = models.CharField(max_length=40)
    year = models.PositiveIntegerField(default=0)
    value = models.PositiveBigIntegerField(default=0)

    class Meta:
        unique_together = [("school", "key", "year")]


class IdempotencyRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=120)
    scope = models.CharField(max_length=64)  # hash of method+path+auth
    status_code = models.PositiveSmallIntegerField()
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("key", "scope")]


class Translation(models.Model):
    key = models.CharField(max_length=160)
    lang = models.CharField(max_length=5)
    text = models.TextField()

    class Meta:
        unique_together = [("key", "lang")]


class SensitiveAccessLog(models.Model):
    """Who read sensitive data (health, discipline, payroll, safeguarding, documents)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school_id = models.UUIDField(db_index=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    resource_type = models.CharField(max_length=80)
    resource_id = models.CharField(max_length=64)
    subject_student_id = models.UUIDField(null=True, blank=True)
    purpose = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
