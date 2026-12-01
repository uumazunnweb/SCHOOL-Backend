from django.conf import settings
from django.db import models

from core.errors import ApiError
from core.models import TenantModel

from .gen_models import *  # noqa: F401,F403  (ResultRule, ReportComment)

from .models_workflow import FROZEN, SHEET_STATES, SHEET_WORKFLOW  # noqa: E402,F401


class ResultSheet(TenantModel):
    """One subject's results for one class in one term (Draft -> ... -> Locked -> Published)."""
    school_class = models.ForeignKey("m11_classes.SchoolClass", on_delete=models.PROTECT, related_name="+")
    subject = models.ForeignKey("m12_curriculum.Subject", on_delete=models.PROTECT, related_name="+")
    term = models.ForeignKey("m06_foundation.Term", on_delete=models.PROTECT, related_name="+")
    rule = models.ForeignKey("m19_results.ResultRule", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    rule_snapshot = models.JSONField(default=dict, blank=True)
    state = models.CharField(max_length=20, choices=[(s, s) for s in SHEET_STATES], default="DRAFT", db_index=True)
    calc_version = models.PositiveIntegerField(default=0)
    teacher = models.ForeignKey("m10_staff.StaffRecord", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)
    locked_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    summary = models.JSONField(default=dict, blank=True)

    class Meta(TenantModel.Meta):
        unique_together = [("school", "school_class", "subject", "term")]


class SubjectResult(TenantModel):
    sheet = models.ForeignKey(ResultSheet, on_delete=models.PROTECT, related_name="+")
    student = models.ForeignKey("m08_students.Student", on_delete=models.PROTECT, related_name="+")
    school_class = models.ForeignKey("m11_classes.SchoolClass", on_delete=models.PROTECT, related_name="+")
    subject = models.ForeignKey("m12_curriculum.Subject", on_delete=models.PROTECT, related_name="+")
    term = models.ForeignKey("m06_foundation.Term", on_delete=models.PROTECT, related_name="+")
    scores = models.JSONField(default=dict)       # {component: {"status","raw"}}
    calc = models.JSONField(default=dict)         # full engine output incl. snapshot
    ca = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    exam = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    total = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    grade = models.CharField(max_length=10, blank=True)
    grade_point = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    remark = models.CharField(max_length=60, blank=True)
    complete = models.BooleanField(default=False)
    passed = models.BooleanField(null=True, blank=True)
    calc_version = models.PositiveIntegerField(default=1)
    rule_version = models.CharField(max_length=20, blank=True)

    class Meta(TenantModel.Meta):
        unique_together = [("school", "sheet", "student")]

    def save(self, *args, **kwargs):
        if not self._state.adding and not getattr(self, "_allow_frozen_write", False):
            if ResultSheet.all_tenants.filter(pk=self.sheet_id, state__in=FROZEN).exists():
                raise ApiError("locked", "This result is locked. Submit a correction request.", 423)
        super().save(*args, **kwargs)


class TermResult(TenantModel):
    student = models.ForeignKey("m08_students.Student", on_delete=models.PROTECT, related_name="+")
    term = models.ForeignKey("m06_foundation.Term", on_delete=models.PROTECT, related_name="+")
    school_class = models.ForeignKey("m11_classes.SchoolClass", on_delete=models.PROTECT, related_name="+")
    subjects = models.JSONField(default=list)
    total = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)
    average = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    gpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    subjects_count = models.PositiveSmallIntegerField(default=0)
    passed_count = models.PositiveSmallIntegerField(default=0)
    failed_count = models.PositiveSmallIntegerField(default=0)
    position = models.PositiveIntegerField(null=True, blank=True)
    class_size = models.PositiveIntegerField(default=0)
    complete = models.BooleanField(default=False)
    promotion_status = models.CharField(max_length=20, blank=True)  # suggestion only; humans approve
    published = models.BooleanField(default=False)
    snapshot = models.JSONField(default=dict, blank=True)

    class Meta(TenantModel.Meta):
        unique_together = [("school", "student", "term")]


class ResultReview(TenantModel):
    sheet = models.ForeignKey(ResultSheet, on_delete=models.PROTECT, related_name="+")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    decision = models.CharField(max_length=12)  # APPROVED | RETURNED | SUBMITTED
    note = models.TextField(blank=True)


class ResultCorrection(TenantModel):
    STATES = [(s, s) for s in ("REQUESTED", "APPROVED", "REJECTED", "APPLIED")]
    subject_result = models.ForeignKey(SubjectResult, on_delete=models.PROTECT, related_name="+")
    reason = models.TextField()
    new_scores = models.JSONField(default=dict)
    new_rule = models.ForeignKey("m19_results.ResultRule", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    old_calc = models.JSONField(default=dict, blank=True)
    new_calc = models.JSONField(default=dict, blank=True)
    state = models.CharField(max_length=12, choices=STATES, default="REQUESTED", db_index=True)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)


class CalculationLog(TenantModel):
    """Immutable: 'How did Ahmad get 81?' answered years later."""
    sheet = models.ForeignKey(ResultSheet, on_delete=models.PROTECT, related_name="+")
    student = models.ForeignKey("m08_students.Student", on_delete=models.PROTECT, related_name="+")
    subject = models.ForeignKey("m12_curriculum.Subject", on_delete=models.PROTECT, related_name="+")
    term = models.ForeignKey("m06_foundation.Term", on_delete=models.PROTECT, related_name="+")
    rule_version = models.CharField(max_length=20, blank=True)
    calc_version = models.PositiveIntegerField(default=1)
    inputs = models.JSONField(default=dict)
    output = models.JSONField(default=dict)
    reason = models.CharField(max_length=40, default="compile")

    def save(self, *a, **k):
        if not self._state.adding:
            raise ApiError("locked", "Calculation logs are immutable.", 423)
        super().save(*a, **k)

    def delete(self, *a, **k):
        raise ApiError("locked", "Calculation logs are immutable.", 423)
