from django.urls import path
from rest_framework.response import Response

from core.errors import ApiError
from core.pagination import StandardPagination
from m02_memberships.views import SchoolView

from . import service
from . import tools as T
from .models import AIRequestLog


def make_ctx(request):
    from django.utils import timezone  # noqa: F401
    return T.ToolContext(user=request.user, school=request.school, perms=request.perms, lang=getattr(request, "lang", "en"))


class AICommand(SchoolView):
    perm = {"POST": "ai.use"}
    throttle_scope = "ai"

    def post(self, request, school_id):
        text = (request.data.get("text") or request.data.get("transcript") or "").strip()
        if not text:
            raise ApiError("validation_error", "text is required.", fields={"text": ["Required."]})
        roles = [r.key for r in request.membership.roles.all()] if request.membership else []
        assistant = request.data.get("assistant") or service.assistant_for(roles)
        return Response(service.command(make_ctx(request), text, assistant=assistant, history=request.data.get("history"), context=request.data.get("context")))


class AIConfirm(SchoolView):
    perm = {"POST": "ai.use"}

    def post(self, request, school_id):
        return Response(service.confirm(make_ctx(request), request.data.get("action_id"), approve=request.data.get("approve", True) is not False))


class AITools(SchoolView):
    perm = {"GET": "ai.use"}

    def get(self, request, school_id):
        return Response({"tools": [{"name": t.name, "write": t.write, "description": t.description} for t in T.tools_for(make_ctx(request))],
                         "never": T.FORBIDDEN_CAPABILITIES})


class AIHistory(SchoolView):
    perm = {"GET": "ai.use"}

    def get(self, request, school_id):
        qs = AIRequestLog.objects.filter(user=request.user).order_by("-created_at")
        pg = StandardPagination()
        return pg.get_paginated_response([{"id": str(r.pk), "assistant": r.assistant, "input": r.input_text, "outcome": r.outcome, "tools": r.tools_used, "at": r.created_at} for r in pg.paginate_queryset(qs, request)])


school_urlpatterns = [
    path("ai/command", AICommand.as_view()),
    path("ai/confirm", AIConfirm.as_view()),
    path("ai/tools", AITools.as_view()),
    path("ai/history", AIHistory.as_view()),
]
urlpatterns = []
