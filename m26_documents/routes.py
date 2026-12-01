import hashlib
import secrets
from datetime import timedelta

from django.urls import path
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError, not_found
from core.tenancy import bypass_tenancy
from m02_memberships.views import SchoolView

from .models import Document, DocumentShare


class NewVersion(SchoolView):
    """Replacing a document never deletes the old one: version N+1 supersedes N."""
    perm = {"POST": "documents.document.update"}

    def post(self, request, school_id, pk):
        old = Document.objects.filter(pk=pk).first()
        f = request.FILES.get("file")
        if not old or not f:
            raise ApiError("validation_error", "file is required.")
        new = Document.objects.create(school=request.school, doc_type=old.doc_type, owner_kind=old.owner_kind, student=old.student, staff=old.staff, title=old.title, file=f,
                                      version_no=old.version_no + 1, supersedes=old, state="PENDING", expires_on=request.data.get("expires_on") or None, sensitivity=old.sensitivity, created_by=request.user)
        old.state = "ARCHIVED_DOC"
        old.save(update_fields=["state"])
        audit("document.new_version", actor=request.user, school=request.school, obj=new, before={"version": old.version_no}, after={"version": new.version_no})
        return Response({"id": str(new.pk), "number": new.number, "version_no": new.version_no}, status=201)


class ShareLink(SchoolView):
    """Time-limited secure link. Sensitive documents never become public links."""
    perm = {"POST": "documents.document_share.create"}

    def post(self, request, school_id, pk):
        d = Document.objects.filter(pk=pk).first()
        if not d:
            raise not_found()
        if d.sensitivity == "RESTRICTED":
            raise ApiError("forbidden", "Restricted documents cannot be shared by link.", 403)
        token = secrets.token_urlsafe(24)
        hours = min(int(request.data.get("hours", 24)), 24 * 7)
        DocumentShare.objects.create(school=request.school, document=d, kind="SECURE_LINK", token_hash=hashlib.sha256(token.encode()).hexdigest(),
                                     expires_at=timezone.now() + timedelta(hours=hours), created_by=request.user)
        audit("document.shared", actor=request.user, school=request.school, obj=d, after={"hours": hours})
        return Response({"token": token, "expires_in_hours": hours}, status=201)


class OpenShared(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "public"

    def get(self, request, token):
        with bypass_tenancy():
            sh = DocumentShare.all_tenants.filter(token_hash=hashlib.sha256(token.encode()).hexdigest(), revoked=False, expires_at__gt=timezone.now()).select_related("document").first()
        if not sh or not sh.document.file:
            raise not_found()
        return Response({"title": sh.document.title, "url": sh.document.file.url, "expires_at": sh.expires_at})


class VerifyPublic(APIView):
    """Public QR verification: confirms validity only, exposing the minimum."""
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "public"

    def get(self, request, token):
        from m20_reports.models import Certificate, ReportCard, Transcript
        with bypass_tenancy():
            for model, label in ((Certificate, "certificate"), (Transcript, "transcript"), (ReportCard, "report card"), (Document, "document")):
                o = model.all_tenants.filter(qr_token=token).select_related("school").first()
                if o:
                    state = getattr(o, "state", "")
                    valid = state in ("ISSUED", "PUBLISHED", "VERIFIED", "APPROVED")
                    student = getattr(o, "student", None)
                    return Response({"found": True, "type": label, "number": getattr(o, "number", ""), "status": "Valid" if valid else ("Revoked" if state == "REVOKED" else state.title()),
                                     "issued_by": o.school.name, "student": f"{student.first_name} {student.last_name[:1]}." if student else None})
        return Response({"found": False, "status": "Not found"}, status=404)


class ExpiryList(SchoolView):
    perm = {"GET": "documents.document.view"}

    def get(self, request, school_id):
        days = int(request.query_params.get("days", 30))
        qs = Document.objects.filter(expires_on__isnull=False, expires_on__lte=timezone.now().date() + timedelta(days=days)).exclude(state="ARCHIVED_DOC").order_by("expires_on")
        return Response({"results": [{"id": str(d.pk), "title": d.title, "expires_on": d.expires_on, "state": d.state} for d in qs[:100]]})


class MissingDocs(SchoolView):
    """'Show all students without a birth certificate.'"""
    perm = {"GET": "documents.document.view"}

    def get(self, request, school_id):
        from m08_students.models import Student
        t = request.query_params.get("doc_type")
        have = Document.objects.filter(doc_type_id=t).exclude(state__in=["REJECTED", "ARCHIVED_DOC"]).values_list("student_id", flat=True)
        qs = Student.objects.filter(lifecycle="ENROLLED").exclude(pk__in=have)
        return Response({"count": qs.count(), "students": [{"id": str(s.pk), "name": f"{s.first_name} {s.last_name}"} for s in qs[:200]]})


urlpatterns = [path("public/verify/<str:token>", VerifyPublic.as_view()), path("public/shared/<str:token>", OpenShared.as_view())]
school_urlpatterns = [path("documents/documents/<uuid:pk>/new-version", NewVersion.as_view()), path("documents/documents/<uuid:pk>/share", ShareLink.as_view()),
                      path("documents/expiring", ExpiryList.as_view()), path("documents/missing", MissingDocs.as_view())]
