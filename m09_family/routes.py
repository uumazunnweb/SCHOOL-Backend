import hashlib
import secrets
from datetime import timedelta

from django.urls import path
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError, not_found
from core.notify import notify
from core.pagination import StandardPagination
from core.tenancy import bypass_tenancy, school_context
from m01_identity.services import normalize_phone
from m02_memberships.views import SchoolView

from .models import Family, FamilyMember, LinkHistory, LinkRequest, PortalAccess, PortalAccessEvent, StudentGuardian
from .signals import ensure_parent_access


# ----------------------------------------------------------- platform level (parent, no school context yet)
class MyFamily(APIView):
    """Family Hub: one account, many children, many schools. Each child's data comes from that school only."""
    def get(self, request):
        fam = Family.objects.filter(primary_account=request.user).first()
        members = [{"id": str(m.pk), "name": m.full_name, "relationship": m.relationship, "phone": m.phone} for m in FamilyMember.objects.filter(family=fam)] if fam else []
        kids = []
        with bypass_tenancy():
            for g in StudentGuardian.objects.filter(guardian_account=request.user).select_related("student", "school"):
                pa = PortalAccess.objects.filter(school=g.school, account=request.user).first()
                kids.append({"student_id": str(g.student_id), "name": f"{g.student.first_name} {g.student.last_name}", "school_id": str(g.school_id), "school": g.school.name,
                             "relationship": g.relationship, "link_state": g.state, "portal_level": pa.level if pa else None})
        return Response({"family": {"id": str(fam.pk), "name": fam.name} if fam else None, "members": members, "children": kids, "schools": len({k["school_id"] for k in kids})})

    def put(self, request):
        fam, _ = Family.objects.get_or_create(primary_account=request.user, defaults={"name": request.data.get("name") or f"{request.user.full_name} family"})
        if request.data.get("name"):
            fam.name = request.data["name"]
            fam.save()
        return Response({"id": str(fam.pk), "name": fam.name})


class FamilyMembers(APIView):
    def post(self, request):
        fam, _ = Family.objects.get_or_create(primary_account=request.user, defaults={"name": f"{request.user.full_name} family"})
        m = FamilyMember.objects.create(family=fam, full_name=request.data.get("full_name", "")[:160], relationship=request.data.get("relationship", "OTHER"), phone=request.data.get("phone", ""))
        return Response({"id": str(m.pk)}, status=201)


class RequestLink(APIView):
    """Parent adds a child by Student ID / Admission No / school code. For privacy, nothing about the child is
    revealed unless the relationship is verified or approved by the school."""
    throttle_scope = "sensitive"

    def post(self, request):
        from m03_school_registration.models import School
        code, ref = (request.data.get("school_code") or "").strip().upper(), (request.data.get("student_ref") or "").strip()
        school = School.objects.filter(code=code, status="ACTIVE").first()
        generic = Response({"state": "SUBMITTED", "message": "We could not verify this relationship automatically. The school has been asked to review it, or contact the school office."}, status=202)
        if not school or not ref:
            return generic
        with school_context(school.pk):
            from m08_students.models import Student
            stu = Student.objects.filter(student_id__iexact=ref).first() or Student.objects.filter(admission_no__iexact=ref).first()
            phone = request.user.phone
            strong = False
            if stu:
                pend = StudentGuardian.objects.filter(student=stu, guardian_account__isnull=True)
                strong = bool(phone) and any(normalize_phone(g.family_member) == phone for g in pend if g.family_member and g.family_member[:1] in "+0123456789")
            lr = LinkRequest.objects.create(school=school, student=stu, requester=request.user, relationship=request.data.get("relationship", "GUARDIAN"), student_ref=ref,
                                            school_code=code, state="MATCHED" if strong else "NEEDS_SCHOOL_REVIEW", match_fields={"phone": strong}, created_by=request.user)
            audit("family.link_requested", actor=request.user, school=school.pk, obj=lr, after={"matched": strong})
            if strong and school.settings.get("auto_link_on_phone_match"):
                from .signals import link_request_approved
                lr.state = "APPROVED"
                lr.save()
                class R:  # minimal request shim
                    user, data = request.user, {}
                link_request_approved(lr, R)
                return Response({"state": "APPROVED", "student_id": str(stu.pk)}, status=201)
        return generic


class MyLinkRequests(APIView):
    def get(self, request):
        with bypass_tenancy():
            qs = LinkRequest.objects.filter(requester=request.user).order_by("-created_at")[:50]
            return Response({"results": [{"id": str(l.pk), "state": l.state, "school": l.school.name, "created_at": l.created_at,
                                          "message": "School requested additional verification." if l.state == "REJECTED" else ""} for l in qs]})


# ----------------------------------------------------------- school side
class PortalAccessAction(SchoolView):
    """Suspend / restrict / restore / archive a parent's access to THIS school only. School-private history."""
    perm = {"POST": "family.portal_access.update"}
    LEVEL = {"suspend": "SUSPENDED", "restrict": "RESTRICTED", "restore": "ACTIVE", "archive": "ARCHIVED"}

    def post(self, request, school_id, pk, action):
        pa = PortalAccess.objects.filter(pk=pk).first()
        if not pa or action not in self.LEVEL:
            raise not_found()
        reason = (request.data.get("reason") or "").strip()
        if not reason:
            raise ApiError("validation_error", "A reason is required.", fields={"reason": ["Required."]})
        roles = {r.key for r in request.membership.roles.all()} if request.membership else set()
        if not roles & {"principal", "school_admin", "portal_admin"}:
            raise ApiError("forbidden", "Only Principal, School Admin or Portal Admin can change portal access.", 403)
        if pa.requires_admin_approval and action == "restore" and "principal" not in roles and "school_admin" not in roles:
            raise ApiError("forbidden", "Restoring this access needs admin approval.", 403)
        before = pa.level
        pa.level, pa.reason = self.LEVEL[action], reason
        now = timezone.now()
        days = int(request.data.get("duration_days") or 0)
        if action == "suspend":
            pa.total_suspensions += 1
            pa.last_suspended_at = now
            pa.suspended_until = now + timedelta(days=days) if days else None
            pa.requires_admin_approval = bool(request.data.get("requires_admin_approval"))
        elif action == "restore":
            pa.total_restorations += 1
            pa.last_restored_at, pa.suspended_until = now, None
        elif action == "restrict":
            pa.restricted_features = request.data.get("restricted_features", ["messaging"])
        pa.save()
        ev = {"suspend": "SUSPENDED", "restrict": "RESTRICTED", "restore": "RESTORED", "archive": "ARCHIVED"}[action]
        PortalAccessEvent.objects.create(school=request.school, access=pa, account=pa.account, action=ev, reason=reason, duration_days=days, start_at=now,
                                         end_at=pa.suspended_until, acted_by=request.user, restore_reason=reason if action == "restore" else "", created_by=request.user)
        audit(f"portal_access.{action}", actor=request.user, school=request.school, obj=pa, before={"level": before}, after={"level": pa.level}, reason=reason)
        if pa.account:
            from m02_memberships.models import Membership
            with bypass_tenancy():
                Membership.objects.filter(account=pa.account, school=request.school).update(status="SUSPENDED" if pa.level == "SUSPENDED" else ("RESTRICTED" if pa.level == "RESTRICTED" else ("ARCHIVED" if pa.level == "ARCHIVED" else "ACTIVE")))
        return Response({"level": pa.level, "total_suspensions": pa.total_suspensions, "total_restorations": pa.total_restorations})


class PortalAccessHistory(SchoolView):
    """Visible only to authorised staff of this school (never to parents, students or other schools)."""
    perm = {"GET": "family.portal_access_event.view"}

    def get(self, request, school_id, pk):
        pa = PortalAccess.objects.filter(pk=pk).first()
        if not pa:
            raise not_found()
        evs = PortalAccessEvent.objects.filter(access=pa).order_by("-created_at")
        return Response({"current": pa.level, "total_suspensions": pa.total_suspensions, "total_restorations": pa.total_restorations, "last_suspended_at": pa.last_suspended_at,
                         "last_restored_at": pa.last_restored_at, "history": [{"n": i + 1, "action": e.action, "at": e.created_at, "by": e.acted_by.member_number if e.acted_by else None,
                                                                              "reason": e.reason, "duration_days": e.duration_days, "end_at": e.end_at, "restore_reason": e.restore_reason}
                                                                             for i, e in enumerate(reversed(list(evs)))]})


class PreviousRegistration(SchoolView):
    """Duplicate / previous-registration detection when re-registering a parent. Never auto-merges."""
    perm = {"GET": "family.portal_access.view"}

    def get(self, request, school_id):
        phone = request.query_params.get("phone")
        try:
            phone = normalize_phone(phone) if phone else None
        except ApiError:
            phone = None
        from m01_identity.models import Account
        acc = Account.objects.filter(phone=phone).first() if phone else None
        if not acc:
            return Response({"found": False})
        pa = PortalAccess.objects.filter(account=acc).first()
        return Response({"found": True, "message": "Possible existing record found. Please verify.", "account": {"member_number": acc.member_number, "name": acc.full_name},
                         "previous_status": pa.level if pa else None, "total_suspensions": pa.total_suspensions if pa else 0,
                         "options": ["view_record", "request_reactivation", "create_new_registration"]})


class RecycleBin(SchoolView):
    perm = {"GET": "foundation.recycle_bin.view"}

    def get(self, request, school_id):
        from core.registry import REGISTRY
        out = []
        for res, spec in REGISTRY.items():
            from core.permission_codes import scope_for
            if scope_for(request.perms, f"{res}.archive") is None:
                continue
            for o in spec.model.objects.filter(status="ARCHIVED").order_by("-archived_at")[:20]:
                out.append({"resource": res, "id": str(o.pk), "title": str(o), "archived_at": o.archived_at})
        return Response({"results": sorted(out, key=lambda r: str(r["archived_at"]), reverse=True)[:100]})


urlpatterns = [path("family", MyFamily.as_view()), path("family/members", FamilyMembers.as_view()), path("family/link-requests", RequestLink.as_view()), path("family/link-requests/mine", MyLinkRequests.as_view())]
school_urlpatterns = [
    path("family/portal-access/<uuid:pk>/history", PortalAccessHistory.as_view()),
    path("family/portal-access/<uuid:pk>/<str:action>", PortalAccessAction.as_view()),
    path("family/previous-registration", PreviousRegistration.as_view()),
    path("recycle-bin", RecycleBin.as_view()),
]
