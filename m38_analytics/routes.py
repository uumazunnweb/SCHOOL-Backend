import csv

from django.http import HttpResponse
from django.urls import path
from rest_framework.response import Response

from core.errors import not_found
from m02_memberships.views import SchoolView

from .domains import DOMAINS


class Analytics(SchoolView):
    perm = {"GET": None}

    def get(self, request, school_id, domain):
        from core.errors import forbidden
        from core.permission_codes import scope_for
        if domain not in DOMAINS:
            raise not_found()
        if scope_for(request.perms, f"analytics.{domain}.view") is None:
            raise forbidden()
        data = DOMAINS[domain](request.query_params)
        if request.query_params.get("export") == "csv":
            if scope_for(request.perms, f"analytics.{domain}.export") is None:
                raise forbidden("You may not export this report.")
            resp = HttpResponse(content_type="text/csv")
            resp["Content-Disposition"] = f'attachment; filename="{domain}.csv"'
            w = csv.writer(resp)
            for k, v in data.items():
                w.writerow([k, v if not isinstance(v, (list, dict)) else str(v)])
            return resp
        return Response({"domain": domain, "data": data})


school_urlpatterns = [path("analytics/<str:domain>", Analytics.as_view())]
urlpatterns = []
