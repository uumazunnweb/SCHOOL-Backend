from django.urls import path
from rest_framework.response import Response

from core.errors import ApiError, not_found
from core.scope import apply_scope, ensure_class_access
from m02_memberships.views import SchoolView

from . import services


class MarkAttendance(SchoolView):
    """Take attendance as usual (bulk). Idempotent per class+date; offline clients send X-Client-Mutation-Id."""
    perm = {"POST": "attendance.attendance_session.create"}

    def post(self, request, school_id):
        cid = request.data.get("school_class")
        ensure_class_access(request, cid)
        return Response(services.bulk_mark(request.school, request.user, cid, request.data.get("date"), request.data.get("entries", []), method=request.data.get("method", "MANUAL")))


class ClassRegister(SchoolView):
    """Register page: stats at the top + per-student Today / Week / Term indicators."""
    perm = {"GET": "attendance.attendance_record.view"}

    def get(self, request, school_id):
        from m08_students.models import Student

        from .models import AttendanceRecord
        cid = request.query_params.get("school_class")
        ensure_class_access(request, cid)
        d = request.query_params.get("date")
        students = Student.objects.filter(current_class_id=cid).exclude(lifecycle__in=["WITHDRAWN", "TRANSFERRED", "GRADUATED"]).order_by("last_name")
        from django.utils import timezone
        day = services.date_cls.fromisoformat(d) if d else timezone.now().date()
        today = {str(r.student_id): r.status_code for r in AttendanceRecord.objects.filter(student__in=students, date=day)}
        rows, counts = [], {}
        for s in students:
            per = services.student_periods(s.pk)
            st = today.get(str(s.pk), "NOT_RECORDED")
            counts[st] = counts.get(st, 0) + 1
            rows.append({"student_id": str(s.pk), "name": f"{s.first_name} {s.last_name}", "today": st,
                         "week": per.get("week", {}).get("percentage"), "term": per.get("term", {}).get("percentage"), "month": per.get("month", {}).get("percentage")})
        marked = sum(v for k, v in counts.items() if k != "NOT_RECORDED")
        present = counts.get("PRESENT", 0) + counts.get("LATE", 0)
        return Response({"date": str(day), "class_attendance_pct": round(100 * present / marked, 1) if marked else None,
                         "present": counts.get("PRESENT", 0), "absent": counts.get("ABSENT", 0), "late": counts.get("LATE", 0), "not_recorded": counts.get("NOT_RECORDED", 0), "rows": rows})


class StudentAttendance360(SchoolView):
    perm = {"GET": "attendance.attendance_record.view"}

    def get(self, request, school_id, pk):
        from m08_students.models import Student
        s = apply_scope(Student.objects.all(), Student, request.scope, request.user, "account").filter(pk=pk).first()
        if not s:
            raise not_found()
        return Response({"student": f"{s.first_name} {s.last_name}", "periods": services.student_periods(s.pk), "weekly_trend": services.weekly_trend(s.pk)})


class ClassComparison(SchoolView):
    perm = {"GET": "attendance.attendance_record.view"}

    def get(self, request, school_id):
        from m08_students.models import Student
        from m11_classes.models import SchoolClass
        out = []
        for c in apply_scope(SchoolClass.objects.all(), SchoolClass, request.scope, request.user, None):
            pcts = [services.student_summary(s.pk, days=30)["percentage"] for s in Student.objects.filter(current_class=c)[:300]]
            pcts = [p for p in pcts if p is not None]
            out.append({"class_id": str(c.pk), "name": c.name, "attendance_pct": round(sum(pcts) / len(pcts), 1) if pcts else None, "students": len(pcts)})
        return Response({"results": sorted(out, key=lambda r: (r["attendance_pct"] is None, r["attendance_pct"]))})


school_urlpatterns = [
    path("attendance/mark", MarkAttendance.as_view()),
    path("attendance/register", ClassRegister.as_view()),
    path("attendance/students/<uuid:pk>/summary", StudentAttendance360.as_view()),
    path("attendance/classes/comparison", ClassComparison.as_view()),
]
urlpatterns = []
