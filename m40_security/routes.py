import json

from django.urls import path
from rest_framework.response import Response

from core.audit import AuditEvent, audit
from core.errors import ApiError, not_found
from core.models import SensitiveAccessLog
from core.pagination import StandardPagination
from m02_memberships.views import SchoolView


class SchoolAudit(SchoolView):
    """This school's PRIVATE audit. Never visible to other schools, parents or students."""
    perm = {"GET": "security.audit.view"}

    def get(self, request, school_id):
        qs = AuditEvent.objects.filter(school_id=request.school.pk, scope="school").order_by("-created_at")
        p = request.query_params
        for f, col in (("action", "action__icontains"), ("actor", "actor_label__icontains"), ("resource_type", "resource_type"), ("resource_id", "resource_id")):
            if p.get(f):
                qs = qs.filter(**{col: p[f]})
        pg = StandardPagination()
        return pg.get_paginated_response([{"id": str(e.pk), "at": e.created_at, "who": e.actor_label, "action": e.action, "resource_type": e.resource_type, "resource_id": e.resource_id,
                                           "before": e.before, "after": e.after, "reason": e.reason, "ip": e.ip} for e in pg.paginate_queryset(qs, request)])


class AccessLogs(SchoolView):
    """Who read sensitive data (health, discipline, payroll, safeguarding)."""
    perm = {"GET": "security.audit.view"}

    def get(self, request, school_id):
        qs = SensitiveAccessLog.objects.filter(school_id=request.school.pk)
        if request.query_params.get("student"):
            qs = qs.filter(subject_student_id=request.query_params["student"])
        pg = StandardPagination()
        return pg.get_paginated_response([{"at": a.created_at, "who": a.actor.member_number if a.actor else None, "resource": a.resource_type, "resource_id": a.resource_id, "purpose": a.purpose} for a in pg.paginate_queryset(qs, request)])


class PersonExport(SchoolView):
    """Data export per person (student). Requires an approved DataExportRequest."""
    perm = {"POST": "security.data_export_request.approve"}

    def post(self, request, school_id, pk):
        from m08_students.models import Student
        from m40_security.models import DataExportRequest
        req = DataExportRequest.objects.filter(pk=pk, state="APPROVED").first()
        if not req or not req.student_id:
            raise not_found("Approved export request not found.")
        s = Student.objects.get(pk=req.student_id)
        from m19_results.models import SubjectResult
        from m15_attendance.models import AttendanceRecord
        data = {"student": {"name": f"{s.first_name} {s.last_name}", "student_id": s.student_id, "admission_no": s.admission_no, "dob": str(s.dob)},
                "results": list(SubjectResult.objects.filter(student=s, sheet__state="PUBLISHED").values("subject__name", "total", "grade")),
                "attendance": list(AttendanceRecord.objects.filter(student=s).values("date", "status_code"))}
        from django.core.files.base import ContentFile
        req.file.save(f"export-{s.student_id}.json", ContentFile(json.dumps(data, default=str).encode()), save=False)
        req.state = "READY"
        req.save()
        audit("data.exported", actor=request.user, school=request.school, obj=req)
        return Response({"file": req.file.url})


class RetentionPreview(SchoolView):
    perm = {"GET": "security.retention_policy.view"}

    def get(self, request, school_id):
        from m40_security.models import RetentionPolicy
        return Response({"policies": list(RetentionPolicy.objects.values("resource", "days", "action", "enabled")),
                         "note": "Permanent deletion runs only when the platform Owner triggers the retention job."})


school_urlpatterns = [path("security/audit", SchoolAudit.as_view()), path("security/access-logs", AccessLogs.as_view()),
                      path("security/data-exports/<uuid:pk>/run", PersonExport.as_view()), path("security/retention", RetentionPreview.as_view())]
urlpatterns = []
