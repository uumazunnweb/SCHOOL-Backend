from datetime import date as date_cls
from datetime import timedelta

from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from core.audit import audit
from core.errors import ApiError
from core.notify import notify

STATUSES = ["PRESENT", "ABSENT", "LATE", "EXCUSED", "MEDICAL", "OFFICIAL_LEAVE", "HALF_DAY", "LEFT_EARLY", "NOT_RECORDED"]


def default_rule():
    from m06_foundation.models import AttendanceRule
    return AttendanceRule.objects.filter(is_default=True).first() or AttendanceRule.objects.first()


def percentage(counts, rule=None):
    """School-configured rule decides what counts as present. NOT_RECORDED is excluded from the denominator."""
    late_ok = True if rule is None else rule.late_counts_as_present
    excused_ok = False if rule is None else rule.excused_counts_as_present
    present = counts.get("PRESENT", 0) + counts.get("OFFICIAL_LEAVE", 0) + counts.get("LEFT_EARLY", 0)
    present += counts.get("LATE", 0) if late_ok else 0
    present += counts.get("HALF_DAY", 0) * 0.5
    if excused_ok:
        present += counts.get("EXCUSED", 0) + counts.get("MEDICAL", 0)
    denom = sum(v for k, v in counts.items() if k != "NOT_RECORDED")
    if not excused_ok:
        pass
    return None if denom == 0 else round(100.0 * present / denom, 1)


def student_summary(student_id, days=30, since=None, until=None):
    from .models import AttendanceRecord
    until = until or timezone.now().date()
    since = since or until - timedelta(days=days)
    rows = AttendanceRecord.objects.filter(student_id=student_id, date__gte=since, date__lte=until).values("status_code").annotate(c=Count("id"))
    counts = {r["status_code"]: r["c"] for r in rows}
    return {"counts": counts, "recorded_days": sum(counts.values()), "percentage": percentage(counts, default_rule()), "from": str(since), "to": str(until)}


def student_periods(student_id):
    """Quick indicators for the register: today / week / month / term / session - only periods the school enabled."""
    from m06_foundation.models import AcademicSession, Term
    rule, today = default_rule(), timezone.now().date()
    enabled = (rule.periods if rule and rule.periods else ["daily", "weekly", "monthly", "term", "session"])
    out = {}
    if "daily" in enabled:
        out["today"] = student_summary(student_id, since=today, until=today)
    if "weekly" in enabled:
        out["week"] = student_summary(student_id, since=today - timedelta(days=today.weekday()), until=today)
    if "monthly" in enabled:
        out["month"] = student_summary(student_id, since=today.replace(day=1), until=today)
    if "term" in enabled:
        t = Term.objects.filter(is_current=True).first()
        if t and t.start_date:
            out["term"] = student_summary(student_id, since=t.start_date, until=today)
    if "session" in enabled:
        s = AcademicSession.objects.filter(is_current=True).first()
        if s and s.start_date:
            out["session"] = student_summary(student_id, since=s.start_date, until=today)
    return out


def weekly_trend(student_id, weeks=6):
    today = timezone.now().date()
    out = []
    for w in range(weeks - 1, -1, -1):
        start = today - timedelta(days=today.weekday() + 7 * w)
        sm = student_summary(student_id, since=start, until=start + timedelta(days=6))
        out.append({"week_start": str(start), "percentage": sm["percentage"], "recorded": sm["recorded_days"]})
    return out


@transaction.atomic
def bulk_mark(school, user, class_id, date, entries, method="MANUAL"):
    """entries: [{student_id, status}]. Absent -> guardians notified; 3 consecutive absences -> alert."""
    from m08_students.models import Student
    from m09_family.models import StudentGuardian
    from m35_command_center.models import Alert

    from .models import AttendanceAlert, AttendanceRecord, AttendanceSession
    d = date_cls.fromisoformat(date) if isinstance(date, str) and date else timezone.now().date()
    if d > timezone.now().date():
        raise ApiError("validation_error", "Attendance cannot be recorded for a future date.", fields={"date": ["Future date."]})
    sess, _ = AttendanceSession.objects.get_or_create(school=school, kind="GENERAL", school_class_id=class_id, date=d, defaults={"taken_by": user, "created_by": user})
    if sess.state == "LOCKED":
        raise ApiError("locked", "This attendance register is locked.", 423)
    ids = set(map(str, Student.objects.filter(current_class_id=class_id).values_list("id", flat=True)))
    applied, skipped = 0, []
    for e in entries:
        sid, st = str(e.get("student_id")), e.get("status", "PRESENT")
        if sid not in ids or st not in STATUSES:
            skipped.append({"student_id": sid, "reason": "not_in_class_or_bad_status"})
            continue
        rec, created = AttendanceRecord.objects.update_or_create(school=school, session=sess, student_id=sid, defaults={
            "date": d, "status_code": st, "method": method, "marked_at": timezone.now(), "note": e.get("note", ""), "created_by": user})
        applied += 1
        if st == "ABSENT":
            stu = Student.objects.get(pk=sid)
            for g in StudentGuardian.objects.filter(student_id=sid, state="LINKED").select_related("guardian_account"):
                if g.guardian_account and g.permissions.get("attendance", True):
                    notify(g.guardian_account, "attendance.absent", school=school, student=stu.first_name, data={"student_id": sid, "date": str(d)}, priority="URGENT")
            recent = list(AttendanceRecord.objects.filter(student_id=sid, date__lte=d).order_by("-date").values_list("status_code", flat=True)[:3])
            if len(recent) == 3 and all(r == "ABSENT" for r in recent):
                if not AttendanceAlert.objects.filter(student_id=sid, kind="REPEATED_ABSENCE", state="OPEN").exists():
                    AttendanceAlert.objects.create(school=school, student_id=sid, kind="REPEATED_ABSENCE", detail="3 consecutive absences (fact, not a judgment).", created_by=user)
                    Alert.objects.create(school=school, kind="attendance", severity="MEDIUM", title=f"{stu.first_name} {stu.last_name}: 3 consecutive absences",
                                         resource_type="Student", resource_id=sid, created_by=user)
    audit("attendance.marked", actor=user, school=school.pk, obj=sess, after={"applied": applied, "date": str(d)})
    return {"session_id": str(sess.pk), "applied": applied, "skipped": skipped, "date": str(d)}
