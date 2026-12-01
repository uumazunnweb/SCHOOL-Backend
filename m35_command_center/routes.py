"""Command Center: READS and AGGREGATES only. Owns no transactional data. See -> Understand -> Act."""
from datetime import timedelta

from django.db.models import Count, Q
from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.audit import AuditEvent
from core.permission_codes import scope_for
from m02_memberships.views import SchoolView

from .models import Alert, ApprovalRequest, DailyBriefing, ExceptionItem, Insight, Task


def _can(request, code):
    return scope_for(request.perms, code) is not None


def role_view(request):
    keys = {r.key for r in request.membership.roles.all()} if request.membership else set()
    for k in ("principal", "school_admin", "accountant", "teacher", "class_teacher", "parent", "student"):
        if k in keys:
            return {"school_admin": "admin", "class_teacher": "teacher"}.get(k, k)
    return "admin"


def safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


class Overview(SchoolView):
    perm = {"GET": None}

    def get(self, request, school_id):
        from m06_foundation.models import Term
        today = timezone.now().date()
        role, out = role_view(request), {}
        out["role_view"] = role
        if role in ("principal", "admin", "teacher") and _can(request, "students.student.view"):
            from m08_students.models import Student
            out["students"] = Student.objects.filter(lifecycle="ENROLLED").count()
        if _can(request, "attendance.attendance_record.view") and role != "parent":
            from m15_attendance.models import AttendanceRecord
            recs = AttendanceRecord.objects.filter(date=today)
            n = recs.count()
            out["attendance_today_pct"] = round(100 * recs.filter(status_code__in=["PRESENT", "LATE"]).count() / n, 1) if n else None
        if _can(request, "lessons.lesson.view") and role != "parent":
            from m13_lessons.models import Lesson
            out["lessons_today"] = Lesson.objects.filter(date=today).count()
            out["lessons_completed_today"] = Lesson.objects.filter(date=today, state="COMPLETED").count()
        if _can(request, "hifz.hifz_session.view") and role in ("principal", "admin", "teacher"):
            from m14_hifz.models import HifzSession
            out["hifz_sessions_today"] = HifzSession.objects.filter(date=today).count()
        if _can(request, "fees.payment.view") and role in ("principal", "accountant", "admin"):
            from django.db.models import Sum

            from m21_fees.models import Invoice, Payment
            out["payments_today_kobo"] = Payment.objects.filter(state="VERIFIED", paid_at__date=today).aggregate(s=Sum("amount_kobo"))["s"] or 0
            out["overdue_invoices"] = Invoice.objects.filter(state="OVERDUE").count()
        if _can(request, "communication.request.view") and role in ("principal", "admin"):
            from m25_communication.models import Request
            out["open_requests"] = Request.objects.filter(state__in=["SUBMITTED", "RECEIVED", "UNDER_REVIEW", "NEEDS_INFORMATION"]).count()
        out["open_alerts"] = Alert.objects.filter(state="OPEN").count() if role in ("principal", "admin", "accountant") else 0
        out["my_tasks"] = Task.objects.filter(assignee=request.user, state="OPEN").count()
        out["pending_approvals"] = ApprovalRequest.objects.filter(state="PENDING").count() if _can(request, "command_center.approval_request.approve") else 0
        term = Term.objects.filter(is_current=True).first()
        out["current_term"] = term.name if term else None
        return Response(out)


class ActionCenter(SchoolView):
    """'Needs your attention' - each item links to the module workflow."""
    perm = {"GET": None}

    def get(self, request, school_id):
        items = []
        for a in Alert.objects.filter(state="OPEN").order_by("severity")[:30]:
            items.append({"type": "alert", "severity": a.severity, "title": a.title, "resource": [a.resource_type, a.resource_id], "id": str(a.pk)})
        for e in ExceptionItem.objects.filter(state="OPEN")[:30]:
            items.append({"type": "exception", "severity": "MEDIUM", "title": e.detail[:120] or e.kind, "id": str(e.pk)})
        order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        items.sort(key=lambda i: order.get(i["severity"], 9))
        return Response({"items": items[:40], "legend": {"alert": "needs action", "exception": "something is off", "task": "assigned work", "insight": "pattern to review"}})


class ApprovalCenter(SchoolView):
    """One queue for the approval types across modules (results, fees, payroll, purchases, events, etc.)."""
    perm = {"GET": None}
    SOURCES = [("results", "m19_results", "ResultSheet", {"state__in": ["SUBMITTED", "UNDER_REVIEW"]}, "results.sheet.approve", "Result sheet"),
               ("admissions", "m07_admissions", "AdmissionApplication", {"state": "SCREENING"}, "admissions.admission_application.approve", "Admission"),
               ("fees.refund", "m21_fees", "Refund", {"state": "REQUESTED"}, "fees.refund.approve", "Refund"),
               ("fees.write_off", "m21_fees", "WriteOff", {"state": "REQUESTED"}, "fees.write_off.approve", "Write-off"),
               ("fees.discount", "m21_fees", "StudentDiscount", {"state": "PENDING"}, "fees.student_discount.approve", "Fee discount"),
               ("payroll", "m24_payroll", "PayRun", {"state": "UNDER_REVIEW"}, "payroll.pay_run.approve", "Payroll"),
               ("purchases", "m23_inventory", "PurchaseRequest", {"state": "SUBMITTED"}, "inventory.purchase_request.approve", "Purchase request"),
               ("stock_adjust", "m23_inventory", "StockCount", {"state": "SUBMITTED"}, "inventory.stock_count.approve", "Stock count"),
               ("asset_transfer", "m30_assets", "AssetTransfer", {"state": "REQUESTED"}, "assets.asset_transfer.approve", "Asset transfer"),
               ("maintenance", "m30_assets", "MaintenanceRequest", {"state": "REPORTED"}, "assets.maintenance_request.approve", "Maintenance"),
               ("events", "m31_events", "Event", {"state": "PENDING_APPROVAL"}, "events.event.approve", "Event"),
               ("leave", "m10_staff", "LeaveRequest", {"state": "PENDING"}, "staff.leave_request.approve", "Leave"),
               ("transfers", "m08_students", "StudentTransfer", {"state": "REQUESTED"}, "students.student_transfer.approve", "Student transfer"),
               ("communications", "m25_communication", "Announcement", {"state": "DRAFT"}, "communication.announcement.approve", "Announcement"),
               ("link_requests", "m09_family", "LinkRequest", {"state": "NEEDS_SCHOOL_REVIEW"}, "family.link_request.approve", "Family link"),
               ("sales_returns", "m22_sales", "SaleReturn", {"state": "REQUESTED"}, "sales.sale_return.approve", "Sale return"),
               ("corrections", "m19_results", "ResultCorrection", {"state": "REQUESTED"}, "results.correction.approve", "Result correction"),
               ("proposals", "m34_community", "Proposal", {"state": "OPEN"}, "community.proposal.approve", "PTA proposal"),
               ("suspensions", "m08_students", "StudentSuspension", {"state": "PROPOSED"}, "students.student_suspension.approve", "Suspension"),
               ("documents", "m26_documents", "Document", {"state": "PENDING"}, "documents.document.approve", "Document verification"),
               ("timetable", "m16_timetable", "TimetableVersion", {"state": "DRAFT"}, "timetable.timetable_version.approve", "Timetable"),
               ("data_export", "m40_security", "DataExportRequest", {"state": "REQUESTED"}, "security.data_export_request.approve", "Data export")]

    def get(self, request, school_id):
        from django.apps import apps
        out = []
        for key, app, model, flt, code, label in self.SOURCES:
            if not _can(request, code):
                continue
            M = apps.get_model(app, model)
            qs = M.objects.filter(**flt)[:20]
            for o in qs:
                out.append({"type": key, "label": label, "id": str(o.pk), "summary": str(o)[:120], "created_at": o.created_at})
        out.sort(key=lambda r: r["created_at"])
        return Response({"count": len(out), "types": len({o["type"] for o in out}), "items": out[:150]})


class Exceptions(SchoolView):
    """Normal things stay quiet; exceptions speak."""
    perm = {"GET": "command_center.exception_item.view"}

    def get(self, request, school_id):
        found = []
        from m15_attendance.models import AttendanceSession
        from m19_results.models import SubjectResult
        from m21_fees.models import Payment
        from m24_payroll.models import PayRunLine
        today = timezone.now().date()
        n = SubjectResult.objects.filter(complete=False, sheet__state__in=["SUBMITTED", "UNDER_REVIEW", "APPROVED"]).count()
        if n:
            found.append({"kind": "results.incomplete_after_submit", "detail": f"{n} incomplete results in submitted sheets"})
        n = Payment.objects.filter(state="PENDING", created_at__lt=timezone.now() - timedelta(days=2)).count()
        if n:
            found.append({"kind": "fees.payment_unverified", "detail": f"{n} payments pending verification for over 2 days"})
        if _can(request, "payroll.pay_run_line.view"):
            n = PayRunLine.objects.exclude(flags=[]).count()
            if n:
                found.append({"kind": "payroll.flags", "detail": f"{n} payroll lines flagged"})
        n = AttendanceSession.objects.filter(date__lt=today, state="OPEN").count()
        if n:
            found.append({"kind": "attendance.unsubmitted", "detail": f"{n} attendance registers still open for past days"})
        return Response({"exceptions": found, "open_items": ExceptionItem.objects.filter(state="OPEN").count()})


class Briefing(SchoolView):
    """Morning briefing / end-of-day summary: generated from facts, a person reviews before sharing."""
    perm = {"GET": "command_center.daily_briefing.view", "POST": "command_center.daily_briefing.create"}

    def _build(self, request, kind):
        data = {}
        from m15_attendance.models import AttendanceRecord
        from m13_lessons.models import Lesson
        from m21_fees.models import Invoice
        from m25_communication.models import Request
        today = timezone.now().date()
        a = AttendanceRecord.objects.filter(date=today)
        data["attendance"] = {"recorded": a.count(), "absent": a.filter(status_code="ABSENT").count()}
        data["academic"] = {"lessons_completed": Lesson.objects.filter(date=today, state="COMPLETED").count(), "pending_records": Lesson.objects.filter(date=today, state="PENDING_RECORD").count()}
        data["finance"] = {"overdue_invoices": Invoice.objects.filter(state="OVERDUE").count()}
        data["communication"] = {"unanswered_requests": Request.objects.filter(state__in=["SUBMITTED", "RECEIVED"]).count()}
        data["alerts_open"] = Alert.objects.filter(state="OPEN").count()
        return data

    def get(self, request, school_id):
        kind = request.query_params.get("kind", "MORNING").upper()
        b = DailyBriefing.objects.filter(date=timezone.now().date(), kind=kind).first()
        return Response({"kind": kind, "briefing": b.content if b else self._build(request, kind), "saved": bool(b), "state": b.state if b else "DRAFT"})

    def post(self, request, school_id):
        kind = request.data.get("kind", "MORNING").upper()
        b, _ = DailyBriefing.objects.update_or_create(school=request.school, date=timezone.now().date(), kind=kind, defaults={"content": self._build(request, kind), "created_by": request.user})
        return Response({"id": str(b.pk), "content": b.content}, status=201)


class HealthScore(SchoolView):
    """Per-area status BASED ON AVAILABLE DATA. Never a fake overall score."""
    perm = {"GET": None}

    def get(self, request, school_id):
        areas = {}
        from m15_attendance.models import AttendanceRecord
        from m19_results.models import ResultSheet
        from m21_fees.models import Invoice
        since = timezone.now().date() - timedelta(days=14)
        n = AttendanceRecord.objects.filter(date__gte=since).count()
        if n >= 50:
            p = AttendanceRecord.objects.filter(date__gte=since, status_code__in=["PRESENT", "LATE"]).count() / n * 100
            areas["attendance"] = {"status": "green" if p >= 90 else "amber" if p >= 80 else "red", "value_pct": round(p, 1)}
        else:
            areas["attendance"] = {"status": "unknown", "reason": "not enough data"}
        total = Invoice.objects.exclude(state__in=["DRAFT", "CANCELLED"]).count()
        if total >= 20:
            od = Invoice.objects.filter(state="OVERDUE").count() / total * 100
            areas["finance"] = {"status": "green" if od < 10 else "amber" if od < 25 else "red", "overdue_pct": round(od, 1)}
        else:
            areas["finance"] = {"status": "unknown", "reason": "not enough data"}
        sheets = ResultSheet.objects.count()
        if sheets:
            late = ResultSheet.objects.filter(state__in=["DRAFT", "SCORES_ENTERING", "CALCULATED"]).count() / sheets * 100
            areas["academic_results"] = {"status": "green" if late < 15 else "amber" if late < 40 else "red", "not_submitted_pct": round(late, 1)}
        else:
            areas["academic_results"] = {"status": "unknown", "reason": "no result sheets yet"}
        return Response({"areas": areas, "overall": None, "note": "Based on available data. No overall score is shown."})


class Drilldown(SchoolView):
    """School -> Campus -> Class -> Section -> Student for attendance."""
    perm = {"GET": "attendance.attendance_record.view"}

    def get(self, request, school_id):
        from m11_classes.models import SchoolClass
        from m15_attendance.services import student_summary
        from m08_students.models import Student
        level, ref = request.query_params.get("level", "school"), request.query_params.get("id")
        if level == "school":
            return Response({"level": "campus", "items": [{"id": str(c.pk), "name": c.name} for c in __import__("m06_foundation.models", fromlist=["Campus"]).Campus.objects.all()]})
        if level == "campus":
            return Response({"level": "class", "items": [{"id": str(c.pk), "name": c.name} for c in SchoolClass.objects.filter(campus_id=ref)]})
        if level == "class":
            return Response({"level": "student", "items": [{"id": str(s.pk), "name": f"{s.first_name} {s.last_name}", **student_summary(s.pk, 30)} for s in Student.objects.filter(current_class_id=ref)[:200]]})
        return Response({"items": []})


class ActivityFeed(SchoolView):
    perm = {"GET": "security.audit.view"}

    def get(self, request, school_id):
        qs = AuditEvent.objects.filter(school_id=request.school.pk).order_by("-created_at")[:50]
        return Response({"results": [{"at": e.created_at, "who": e.actor_label, "action": e.action, "resource": e.resource_type} for e in qs]})


class Tell(SchoolView):
    """'Tell Umazun': universal command box -> AI assistant (same confirm-before-write rules)."""
    perm = {"POST": "ai.use"}

    def post(self, request, school_id):
        from m36_ai import service
        from m36_ai.routes import make_ctx
        roles = [r.key for r in request.membership.roles.all()] if request.membership else []
        return Response(service.command(make_ctx(request), request.data.get("text", ""), assistant=service.assistant_for(roles)))


school_urlpatterns = [path("command-center/overview", Overview.as_view()), path("command-center/action-center", ActionCenter.as_view()), path("command-center/approvals", ApprovalCenter.as_view()),
                      path("command-center/exceptions-live", Exceptions.as_view()), path("command-center/briefing", Briefing.as_view()), path("command-center/health", HealthScore.as_view()),
                      path("command-center/drilldown", Drilldown.as_view()), path("command-center/activity", ActivityFeed.as_view()), path("command-center/tell", Tell.as_view())]
urlpatterns = []
