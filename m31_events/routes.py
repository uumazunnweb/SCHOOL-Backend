from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.errors import ApiError, not_found
from m02_memberships.views import SchoolView

from .models import Event, EventRegistration, EventResourceBooking


class Register(SchoolView):
    perm = {"POST": "events.event_registration.create"}

    def post(self, request, school_id, pk):
        ev = Event.objects.filter(pk=pk, state__in=["APPROVED", "OPEN"]).first()
        if not ev:
            raise not_found("Event is not open for registration.")
        if ev.requires_consent and not request.data.get("consent_given"):
            raise ApiError("validation_error", "Parent consent is required for this event.", fields={"consent_given": ["Required."]})
        taken = EventRegistration.objects.filter(event=ev).exclude(state="CANCELLED").count()
        state = "WAITLIST" if ev.capacity and taken >= ev.capacity else "REGISTERED"
        r, created = EventRegistration.objects.get_or_create(school=request.school, event=ev, student_id=request.data.get("student"), account=request.user,
                                                              defaults={"state": state, "consent_given": bool(request.data.get("consent_given")), "created_by": request.user})
        if not created:
            raise ApiError("conflict", "Already registered.", 409)
        import secrets
        r.qr_token = secrets.token_urlsafe(14)
        r.save(update_fields=["qr_token"])
        return Response({"id": str(r.pk), "state": r.state, "qr": r.qr_token}, status=201)


class CheckIn(SchoolView):
    perm = {"POST": "events.event_registration.update"}

    def post(self, request, school_id, pk):
        r = EventRegistration.objects.filter(event_id=pk, qr_token=request.data.get("qr")).first()
        if not r:
            raise not_found("Invalid QR.")
        if r.state == "ATTENDED":
            return Response({"already": True})
        r.state, r.checkin_at = "ATTENDED", timezone.now()
        r.save()
        return Response({"checked_in": True})


class BookResource(SchoolView):
    """Room/resource booking with conflict detection."""
    perm = {"POST": "events.event_resource_booking.create"}

    def post(self, request, school_id, pk):
        from django.utils.dateparse import parse_datetime
        s, e = parse_datetime(request.data.get("start_at", "")), parse_datetime(request.data.get("end_at", ""))
        room = request.data.get("room")
        if not (s and e and s < e):
            raise ApiError("validation_error", "Valid start_at and end_at are required.")
        clash = EventResourceBooking.objects.filter(room_id=room, start_at__lt=e, end_at__gt=s).exclude(event_id=pk).exists() if room else False
        if clash:
            raise ApiError("conflict", "That room is already booked in this time.", 409)
        b = EventResourceBooking.objects.create(school=request.school, event_id=pk, resource=request.data.get("resource", ""), room_id=room, start_at=s, end_at=e, created_by=request.user)
        return Response({"id": str(b.pk)}, status=201)


class EventSummary(SchoolView):
    perm = {"GET": "events.event.view"}

    def get(self, request, school_id, pk):
        from .models import EventBudgetLine, EventFeedback
        ev = Event.objects.filter(pk=pk).first()
        if not ev:
            raise not_found()
        regs = EventRegistration.objects.filter(event=ev)
        rev = sum(b.amount_kobo for b in EventBudgetLine.objects.filter(event=ev, kind="REVENUE"))
        exp = sum(b.amount_kobo for b in EventBudgetLine.objects.filter(event=ev, kind="EXPENSE"))
        fb = list(EventFeedback.objects.filter(event=ev).values_list("rating", flat=True))
        return Response({"registered": regs.exclude(state="CANCELLED").count(), "attended": regs.filter(state="ATTENDED").count(), "revenue_kobo": rev, "expense_kobo": exp,
                         "rating_avg": round(sum(fb) / len(fb), 2) if fb else None})


school_urlpatterns = [path("events/events/<uuid:pk>/register", Register.as_view()), path("events/events/<uuid:pk>/check-in", CheckIn.as_view()),
                      path("events/events/<uuid:pk>/book-resource", BookResource.as_view()), path("events/events/<uuid:pk>/summary", EventSummary.as_view())]
urlpatterns = []
