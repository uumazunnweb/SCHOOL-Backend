from django.urls import path
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from core.pagination import StandardPagination
from m02_memberships.views import SchoolView

from .models import Notification, NotificationPreference


def nd(n):
    return {"id": str(n.pk), "kind": n.kind, "title": n.title, "body": n.body, "data": n.data, "priority": n.priority, "read": bool(n.read_at), "at": n.created_at}


class MyNotifications(APIView):
    def get(self, request):
        qs = Notification.objects.filter(account=request.user)
        if request.query_params.get("school"):
            qs = qs.filter(school_id=request.query_params["school"])
        if request.query_params.get("unread") == "true":
            qs = qs.filter(read_at__isnull=True)
        pg = StandardPagination()
        return pg.get_paginated_response([nd(n) for n in pg.paginate_queryset(qs, request)])


class MarkRead(APIView):
    def post(self, request):
        ids = request.data.get("ids")
        qs = Notification.objects.filter(account=request.user, read_at__isnull=True)
        if ids:
            qs = qs.filter(pk__in=ids)
        return Response({"updated": qs.update(read_at=timezone.now())})


class Preferences(APIView):
    def get(self, request):
        p = NotificationPreference.objects.filter(account=request.user, school_id=None).first()
        return Response({"push": p.push if p else True, "sms": p.sms if p else False, "email": p.email if p else False, "whatsapp": p.whatsapp if p else False, "digest": p.digest if p else "IMMEDIATE"})

    def put(self, request):
        d = {k: request.data[k] for k in ("push", "sms", "email", "whatsapp", "digest") if k in request.data}
        p, _ = NotificationPreference.objects.update_or_create(account=request.user, school_id=None, defaults=d)
        return Response({"ok": True})


urlpatterns = [path("notifications", MyNotifications.as_view()), path("notifications/read", MarkRead.as_view()), path("notifications/preferences", Preferences.as_view())]
school_urlpatterns = []
