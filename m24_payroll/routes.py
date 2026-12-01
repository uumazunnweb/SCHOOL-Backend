from django.urls import path
from rest_framework.response import Response

from core.audit import audit
from core.errors import not_found
from core.models import SensitiveAccessLog
from m02_memberships.views import SchoolView

from .models import PayRun, PayRunLine


class RunLines(SchoolView):
    """Review screen: each line with variance vs previous month and validation flags. Every read audited."""
    perm = {"GET": "payroll.pay_run_line.view"}

    def get(self, request, school_id, pk):
        run = PayRun.objects.filter(pk=pk).first()
        if not run:
            raise not_found()
        SensitiveAccessLog.objects.create(school_id=request.school.pk, actor=request.user, resource_type="payroll.pay_run", resource_id=str(pk), purpose="review")
        return Response({"period": run.period, "state": run.state, "totals": {"gross_kobo": run.gross_kobo, "deductions_kobo": run.deductions_kobo, "net_kobo": run.net_kobo},
                         "exceptions": PayRunLine.objects.filter(run=run).exclude(flags=[]).count(),
                         "lines": [{"staff": l.staff.full_name, "gross_kobo": l.gross_kobo, "deductions_kobo": l.deductions_kobo, "net_kobo": l.net_kobo, "previous_net_kobo": l.previous_net_kobo, "variance": l.variance, "flags": l.flags, "state": l.state}
                                   for l in PayRunLine.objects.filter(run=run).select_related("staff")]})


school_urlpatterns = [path("payroll/pay-runs/<uuid:pk>/lines", RunLines.as_view())]
urlpatterns = []
