from django.urls import path
from rest_framework.response import Response

from m02_memberships.views import SchoolView

from .services import search


class SearchView(SchoolView):
    perm = {"GET": None}

    def get(self, request, school_id):
        res = request.query_params.get("resource")
        return Response({"q": request.query_params.get("q", ""), "results": search(request.user, request.school, request.perms, request.query_params.get("q"), limit=int(request.query_params.get("limit", 20)), resources=[res] if res else None)})


school_urlpatterns = [path("search", SearchView.as_view())]
urlpatterns = []
