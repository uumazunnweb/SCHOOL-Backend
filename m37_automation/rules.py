"""Custom rule evaluation: trigger names map to simple, safe condition checks and actions (no code execution)."""
from django.utils import timezone

from core.notify import notify


def evaluate(school, rule):
    """actions: [{"type": "alert"|"notify_role"|"task", ...}]. Triggers: attendance.low | fees.overdue | custom.count"""
    cond = rule.condition or {}
    fired = {"matched": 0}
    if rule.trigger == "fees.overdue":
        from m21_fees.models import Invoice
        matched = Invoice.objects.filter(state="OVERDUE").count()
    elif rule.trigger == "attendance.low":
        from m08_students.models import Student
        from m15_attendance.services import student_summary
        thr = float(cond.get("threshold", 75))
        matched = sum(1 for s in Student.objects.filter(lifecycle="ENROLLED")[:1000]
                      if (lambda sm: sm["recorded_days"] and sm["percentage"] is not None and sm["percentage"] < thr)(student_summary(s.pk, days=int(cond.get("days", 30)))))
    else:
        matched = 0
    fired["matched"] = matched
    if matched >= int(cond.get("min_count", 1)):
        for a in rule.actions or []:
            if a.get("type") == "alert":
                from m35_command_center.models import Alert
                Alert.objects.create(school=school, kind=rule.trigger, severity=a.get("severity", "MEDIUM"), title=a.get("title", rule.name)[:200], detail=f"{matched} matched")
            elif a.get("type") == "task":
                from m35_command_center.models import Task
                Task.objects.create(school=school, title=a.get("title", rule.name)[:200], source="automation", detail=f"{matched} matched")
            elif a.get("type") == "notify_role":
                from m02_memberships.models import Membership
                for m in Membership.objects.filter(school=school, status="ACTIVE", roles__key=a.get("role", "principal")).select_related("account").distinct():
                    notify(m.account, "automation", school=school, title=a.get("title", rule.name), body=f"{matched} matched", priority="IMPORTANT")
    return fired
