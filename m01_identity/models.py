import uuid

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone

from core import numbers


class AccountManager(BaseUserManager):
    use_in_migrations = False

    def create_account(self, full_name, password, email=None, phone=None, account_type="person", **extra):
        if not (email or phone):
            raise ValueError("email or phone required")
        acc = self.model(full_name=full_name, email=(email or "").lower() or None, phone=phone or None,
                         account_type=account_type, **extra)
        for _ in range(5):
            acc.member_number = numbers.member_number(settings.APP_PREFIX)
            if not self.model.objects.filter(member_number=acc.member_number).exists():
                break
        acc.set_password(password)
        acc.save()
        return acc


class Account(AbstractBaseUser):
    TYPES = [("person", "Person"), ("teacher", "Teacher")]
    STATUS = [("ACTIVE", "Active"), ("RESTRICTED", "Restricted"), ("SUSPENDED", "Suspended"), ("ARCHIVED", "Archived")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    member_number = models.CharField(max_length=40, unique=True, editable=False)
    full_name = models.CharField(max_length=200)
    email = models.EmailField(null=True, blank=True, unique=True)
    phone = models.CharField(max_length=20, null=True, blank=True, unique=True)
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    account_type = models.CharField(max_length=10, choices=TYPES, default="person")  # label only, grants nothing
    status = models.CharField(max_length=12, choices=STATUS, default="ACTIVE", db_index=True)
    is_platform_owner = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=False)
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    language = models.CharField(max_length=5, default="en")
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, blank=True)
    address = models.TextField(blank=True)
    bio = models.TextField(blank=True)
    photo = models.FileField(upload_to="photos/", null=True, blank=True)
    merged_into = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="merged_from")
    date_joined = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "member_number"
    REQUIRED_FIELDS = ["full_name"]
    objects = AccountManager()

    class Meta:
        indexes = [models.Index(fields=["full_name"])]

    def __str__(self):
        return f"{self.full_name} ({self.member_number})"

    def save(self, *a, **k):
        if self.email:
            self.email = self.email.strip().lower()
        else:
            self.email = None
        super().save(*a, **k)


class RefreshSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="sessions")
    token_hash = models.CharField(max_length=64, unique=True)
    family = models.UUIDField(default=uuid.uuid4, db_index=True)
    device = models.CharField(max_length=255, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    rotated_at = models.DateTimeField(null=True, blank=True)


class LoginEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(Account, null=True, on_delete=models.CASCADE, related_name="login_events")
    identifier = models.CharField(max_length=200)
    success = models.BooleanField()
    reason = models.CharField(max_length=40, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    device = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class PasswordResetRequest(models.Model):
    STATUS = [("PENDING", "Pending"), ("EXECUTED", "Executed"), ("DISMISSED", "Dismissed")]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    identifier = models.CharField(max_length=200)
    account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL, related_name="reset_requests")
    requested_by = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    school_id = models.UUIDField(null=True, blank=True)
    note = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="PENDING", db_index=True)
    executed_by = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    executed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
