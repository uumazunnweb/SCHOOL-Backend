"""Aggregated facts per domain (counts, rates, trends). Never judgments. Permission: analytics.<domain>.view."""
from datetime import timedelta

from django.db.models import Avg, Count, Sum
from django.utils import timezone


def academic(p):
    from m19_results.models import SubjectResult, TermResult
    qs = SubjectResult.objects.filter(sheet__state__in=["LOCKED", "PUBLISHED"], total__isnull=False)
    if p.get("term"):
        qs = qs.filter(term_id=p["term"])
    by_subject = qs.values("subject__name").annotate(avg=Avg("total"), n=Count("id")).order_by("-avg")
    passed = qs.filter(passed=True).count()
    return {"subjects": [{"subject": r["subject__name"], "average": round(float(r["avg"]), 2), "results": r["n"]} for r in by_subject],
            "pass_rate_pct": round(100 * passed / qs.count(), 1) if qs.count() else None, "term_results": TermResult.objects.filter(published=True).count()}


def attendance(p):
    from m15_attendance.models import AttendanceRecord
    since = timezone.now().date() - timedelta(days=int(p.get("days", 30)))
    qs = AttendanceRecord.objects.filter(date__gte=since)
    by = dict(qs.values_list("status_code").annotate(c=Count("id")))
    n = sum(by.values())
    daily = list(qs.values("date").annotate(n=Count("id")).order_by("date"))
    return {"counts": by, "present_pct": round(100 * (by.get("PRESENT", 0) + by.get("LATE", 0)) / n, 1) if n else None, "days": len(daily)}


def fees(p):
    from m21_fees.models import Invoice
    agg = Invoice.objects.exclude(state__in=["DRAFT", "CANCELLED"]).aggregate(t=Sum("total_kobo"), p=Sum("paid_kobo"))
    t, pd = agg["t"] or 0, agg["p"] or 0
    return {"billed_kobo": t, "collected_kobo": pd, "outstanding_kobo": t - pd, "collection_rate_pct": round(100 * pd / t, 1) if t else None,
            "by_state": dict(Invoice.objects.values_list("state").annotate(c=Count("id")))}


def finance(p):
    from m21_fees.models import JournalLine
    rows = JournalLine.objects.values("account__code", "account__name").annotate(d=Sum("debit_kobo"), c=Sum("credit_kobo"))
    return {"accounts": [{"code": r["account__code"], "name": r["account__name"], "debit_kobo": r["d"] or 0, "credit_kobo": r["c"] or 0} for r in rows]}


def hr(p):
    from m10_staff.models import StaffRecord
    return {"by_state": dict(StaffRecord.objects.values_list("state").annotate(c=Count("id"))), "teachers": StaffRecord.objects.filter(is_teacher=True, state="ACTIVE").count()}


def payroll(p):
    from m24_payroll.models import PayRun
    return {"runs": [{"period": r.period, "state": r.state, "staff": r.staff_count, "net_kobo": r.net_kobo} for r in PayRun.objects.order_by("-created_at")[:12]]}


def inventory(p):
    from m23_inventory.models import StockLevel
    return {"low_stock": StockLevel.objects.filter(quantity__lte=0).count(), "items": StockLevel.objects.count()}


def assets(p):
    from m30_assets.models import Asset, MaintenanceRequest
    return {"by_state": dict(Asset.objects.values_list("state").annotate(c=Count("id"))), "open_maintenance": MaintenanceRequest.objects.exclude(state__in=["COMPLETED", "REJECTED"]).count()}


def transport(p):
    from m27_transport.models import Trip
    return {"trips_by_state": dict(Trip.objects.values_list("state").annotate(c=Count("id"))), "delayed": Trip.objects.filter(state="DELAYED").count()}


def library(p):
    from m29_library.models import Loan
    return {"issued": Loan.objects.filter(state="ISSUED").count(), "overdue": Loan.objects.filter(state="OVERDUE").count()}


def welfare(p):
    """Counts only (facts). No names, no judgments."""
    from m32_discipline.models import Case
    return {"cases_by_state": dict(Case.objects.values_list("state").annotate(c=Count("id"))), "by_kind": dict(Case.objects.values_list("kind").annotate(c=Count("id")))}


def events(p):
    from m31_events.models import Event
    return {"by_state": dict(Event.objects.values_list("state").annotate(c=Count("id")))}


def lms(p):
    from m33_lms.models import CourseEnrolment
    return {"enrolments": CourseEnrolment.objects.count(), "avg_progress": float(CourseEnrolment.objects.aggregate(a=Avg("progress"))["a"] or 0)}


def engagement(p):
    from m25_communication.models import AnnouncementReceipt
    n = AnnouncementReceipt.objects.count()
    return {"announcement_read_rate_pct": round(100 * AnnouncementReceipt.objects.filter(read_at__isnull=False).count() / n, 1) if n else None}


def workload(p):
    from m13_lessons.models import Lesson
    rows = Lesson.objects.values("teacher__full_name").annotate(n=Count("id")).order_by("-n")[:30]
    return {"lessons_per_teacher": [{"teacher": r["teacher__full_name"], "lessons": r["n"]} for r in rows]}


def kpis(p):
    return {"attendance": attendance(p), "fees": fees(p), "academic": academic(p)}


DOMAINS = {f.__name__: f for f in (academic, attendance, fees, finance, hr, payroll, inventory, assets, transport, library, welfare, events, lms, engagement, workload, kpis)}
