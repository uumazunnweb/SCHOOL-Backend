import hashlib

from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError, not_found
from core.notify import notify
from m02_memberships.views import SchoolView

from .models import AuthorizedPickup, StudentTransport, Trip, TripLog


class LogEvent(SchoolView):
    """Pickup / drop-off scan. Parents of that child (only) are notified."""
    perm = {"POST": "transport.trip_log.create"}
    MSG = {"PICKED_UP": "has been picked up", "ARRIVED": "has arrived at school", "DROPPED_OFF": "has been dropped off"}

    def post(self, request, school_id, pk):
        from m08_students.models import Student
        from m09_family.models import StudentGuardian
        trip = Trip.objects.filter(pk=pk).first()
        stu = Student.objects.filter(qr_token=request.data.get("qr")).first() or Student.objects.filter(pk=request.data.get("student")).first()
        if not trip or not stu:
            raise not_found("Trip or student not found.")
        event = request.data.get("event", "PICKED_UP")
        if not StudentTransport.objects.filter(student=stu, route=trip.route, active=True).exists():
            event = "WRONG_BUS"
        log = TripLog.objects.create(school=request.school, trip=trip, student=stu, event=event, method=request.data.get("method", "QR"), at=timezone.now(), stop_id=request.data.get("stop"), created_by=request.user)
        if event == "WRONG_BUS":
            from m35_command_center.models import Alert
            Alert.objects.create(school=request.school, kind="transport", severity="HIGH", title=f"{stu.first_name} scanned on the wrong bus ({trip.number})", resource_type="Trip", resource_id=str(trip.pk))
        elif event in self.MSG:
            for g in StudentGuardian.objects.filter(student=stu, state="LINKED").select_related("guardian_account"):
                if g.guardian_account and g.permissions.get("transport", True):
                    notify(g.guardian_account, "transport.event", school=request.school, title=f"{stu.first_name} {self.MSG[event]}", data={"trip": str(trip.pk)})
        return Response({"event": event, "id": str(log.pk)}, status=201)


class VerifyPickup(SchoolView):
    """Authorised pickup by PIN or QR; anything else is flagged for the manual verification workflow."""
    perm = {"POST": "transport.authorized_pickup.view"}

    def post(self, request, school_id, student_id):
        pin = hashlib.sha256((request.data.get("pin") or "").encode()).hexdigest()
        ok = AuthorizedPickup.objects.filter(student_id=student_id, active=True).filter(pin_hash=pin).first() or AuthorizedPickup.objects.filter(student_id=student_id, active=True, qr_token=request.data.get("qr", "-")).first()
        audit("transport.pickup_check", actor=request.user, school=request.school, resource_type="Student", resource_id=student_id, after={"authorized": bool(ok)})
        if not ok:
            return Response({"authorized": False, "message": "Pickup not authorized. Follow the manual verification workflow."}, status=200)
        return Response({"authorized": True, "name": ok.name, "relationship": ok.relationship})


class RegisterPickup(SchoolView):
    perm = {"POST": "transport.authorized_pickup.create"}

    def post(self, request, school_id):
        pin = request.data.get("pin")
        if not pin or len(str(pin)) < 4:
            raise ApiError("validation_error", "A PIN of at least 4 digits is required.")
        a = AuthorizedPickup.objects.create(school=request.school, student_id=request.data.get("student"), name=request.data.get("name", ""), relationship=request.data.get("relationship", ""),
                                            phone=request.data.get("phone", ""), pin_hash=hashlib.sha256(str(pin).encode()).hexdigest(), created_by=request.user)
        return Response({"id": str(a.pk)}, status=201)


school_urlpatterns = [path("transport/trips/<uuid:pk>/log", LogEvent.as_view()), path("transport/pickups/<uuid:student_id>/verify", VerifyPickup.as_view()), path("transport/pickups", RegisterPickup.as_view())]
urlpatterns = []
