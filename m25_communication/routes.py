from datetime import timedelta

from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.errors import not_found
from m02_memberships.views import SchoolView

from .models import Announcement, AnnouncementReceipt, EmergencyAck, EmergencyAlert, Request


class AnnouncementMine(SchoolView):
    perm = {"GET": "communication.announcement.view"}

    def get(self, request, school_id):
        recs = AnnouncementReceipt.objects.filter(account=request.user).select_related("announcement").order_by("-created_at")[:50]
        return Response({"results": [{"id": str(r.announcement_id), "title": r.announcement.title, "body": r.announcement.body, "priority": r.announcement.priority, "read": bool(r.read_at),
                                      "requires_ack": r.announcement.requires_ack, "acknowledged": bool(r.acknowledged_at), "at": r.delivered_at} for r in recs]})


class AnnouncementRead(SchoolView):
    perm = {"POST": "communication.announcement.view"}

    def post(self, request, school_id, pk, action):
        r = AnnouncementReceipt.objects.filter(announcement_id=pk, account=request.user).first()
        if not r:
            raise not_found()
        if action == "ack":
            r.acknowledged_at = r.read_at = r.acknowledged_at or timezone.now()
        else:
            r.read_at = r.read_at or timezone.now()
        r.save()
        return Response({"ok": True})


class AnnouncementStats(SchoolView):
    perm = {"GET": "communication.announcement.update"}

    def get(self, request, school_id, pk):
        qs = AnnouncementReceipt.objects.filter(announcement_id=pk)
        return Response({"sent": qs.count(), "read": qs.filter(read_at__isnull=False).count(), "acknowledged": qs.filter(acknowledged_at__isnull=False).count()})


class EmergencyAckView(SchoolView):
    perm = {"POST": "communication.emergency_alert.view", "GET": "communication.emergency_alert.update"}

    def post(self, request, school_id, pk):
        if not EmergencyAlert.objects.filter(pk=pk, state="SENT").exists():
            raise not_found()
        EmergencyAck.objects.get_or_create(school=request.school, alert_id=pk, account=request.user, defaults={"acknowledged_at": timezone.now(), "created_by": request.user})
        return Response({"ok": True})

    def get(self, request, school_id, pk):
        al = EmergencyAlert.objects.filter(pk=pk).first()
        if not al:
            raise not_found()
        ack = EmergencyAck.objects.filter(alert=al).count()
        return Response({"notified": al.recipients_count, "acknowledged": ack, "pending": max(al.recipients_count - ack, 0)})


class RequestSatisfaction(SchoolView):
    perm = {"POST": "communication.request.view"}

    def post(self, request, school_id, pk):
        r = Request.objects.filter(pk=pk, requester=request.user, state="COMPLETED").first()
        if not r:
            raise not_found("Only completed requests can be rated.")
        r.satisfaction, r.satisfaction_comment = request.data.get("satisfaction", "")[:20], request.data.get("comment", "")
        r.save(update_fields=["satisfaction", "satisfaction_comment"])
        return Response({"ok": True})


class CommunicationDashboard(SchoolView):
    perm = {"GET": "communication.request.update"}

    def get(self, request, school_id):
        now = timezone.now()
        open_states = ["SUBMITTED", "RECEIVED", "UNDER_REVIEW", "NEEDS_INFORMATION"]
        qs = Request.objects.filter(state__in=open_states)
        return Response({"open_requests": qs.count(), "overdue": qs.filter(sla_due__lt=now).count(), "completed_today": Request.objects.filter(state="COMPLETED", updated_at__date=now.date()).count(),
                         "unresolved_complaints": qs.filter(is_complaint=True).count(), "appointment_requests": __import__("m25_communication.models", fromlist=["Appointment"]).Appointment.objects.filter(state="REQUESTED").count(),
                         "approaching_sla": qs.filter(sla_due__gte=now, sla_due__lte=now + timedelta(hours=6)).count()})


school_urlpatterns = [
    path("communication/my-announcements", AnnouncementMine.as_view()),
    path("communication/announcements/<uuid:pk>/stats", AnnouncementStats.as_view()),
    path("communication/announcements/<uuid:pk>/<str:action>", AnnouncementRead.as_view()),
    path("communication/emergency-alerts/<uuid:pk>/ack", EmergencyAckView.as_view()),
    path("communication/requests/<uuid:pk>/satisfaction", RequestSatisfaction.as_view()),
    path("communication/dashboard", CommunicationDashboard.as_view()),
]
urlpatterns = []
