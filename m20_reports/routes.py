from django.urls import path
from rest_framework.response import Response

from core.errors import ApiError, not_found
from core.scope import apply_scope
from m02_memberships.views import SchoolView

from . import services


class GenerateReportCard(SchoolView):
    perm = {"POST": "reports.report_card.create"}

    def post(self, request, school_id):
        from m06_foundation.models import Term
        from m08_students.models import Student
        term = Term.objects.filter(pk=request.data.get("term")).first()
        if not term:
            raise ApiError("validation_error", "term is required.")
        qs = apply_scope(Student.objects.all(), Student, request.scope, request.user, "account")
        if request.data.get("school_class"):
            qs = qs.filter(current_class_id=request.data["school_class"])
        if request.data.get("student"):
            qs = qs.filter(pk=request.data["student"])
        done, failed = 0, []
        for s in qs[:500]:
            try:
                services.generate_report_card(s, term, request.user)
                done += 1
            except ApiError as e:
                failed.append({"student": str(s.pk), "reason": e.message})
        return Response({"generated": done, "failed": failed}, status=201)


class ReportCardPdf(SchoolView):
    perm = {"GET": "reports.report_card.view"}

    def get(self, request, school_id, pk):
        from .models import ReportCard
        rc = apply_scope(ReportCard.objects.all(), ReportCard, request.scope, request.user, "student__account").filter(pk=pk).first()
        if not rc or (request.scope in ("own", "own_children") and rc.state != "PUBLISHED"):
            raise not_found()
        return Response({"number": rc.number, "state": rc.state, "pdf": rc.pdf.url if rc.pdf else None, "data": rc.data})


school_urlpatterns = [path("reports/generate-report-cards", GenerateReportCard.as_view()), path("reports/report-cards/<uuid:pk>/document", ReportCardPdf.as_view())]
urlpatterns = []
