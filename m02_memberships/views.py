from django.db.models import Q as models_Q
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError, forbidden, not_found
from core.pagination import paginate_list
from core.permissions import SchoolAccess
from core.tenancy import bypass_tenancy

from . import services
from .models import Invitation, Membership, Role
from .templates import INVITABLE_ROLES


class InvitationSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="school.name", read_only=True)

    class Meta:
        model = Invitation
        fields = ["id", "school", "school_name", "role_key", "code_hint", "contact", "message", "class_ids", "subject_ids",
                  "department", "source", "status", "expires_at", "created_at", "responded_at"]


class SchoolView(APIView):
    """Base for school-scoped APIViews: set `perm` map by HTTP method."""
    permission_classes = [SchoolAccess]
    perm = {}
    allow_inactive_school = False

    def get_permission_code(self, request):
        """Fail closed: if the view declares permissions, an undeclared HTTP method is denied."""
        if request.method in self.perm:
            return self.perm[request.method]
        return "__undeclared__.method.deny" if self.perm else None

    def initial(self, request, *a, **k):
        super().initial(request, *a, **k)
        from core.tenancy import set_school
        self._tok = set_school(self.kwargs["school_id"])

    def finalize_response(self, request, response, *a, **k):
        tok = getattr(self, "_tok", None)
        if tok is not None:
            from core.tenancy import reset_school
            reset_school(tok)
            self._tok = None
        return super().finalize_response(request, response, *a, **k)


class MyPermissionsView(SchoolView):
    perm = {}
    allow_inactive_school = True

    def get(self, request, school_id):
        return Response({"school_id": str(school_id), "perms": request.perms.to_dict() if hasattr(request.perms, "to_dict") else request.perms,
                         "roles": [r.key for r in request.membership.roles.all()] if request.membership else [],
                         "status": request.membership.status if request.membership else "SUPPORT_ACCESS",
                         "read_only": request.support_access})


class InvitationListCreate(SchoolView):
    perm = {"GET": "members.invitation.view", "POST": "members.invitation.create"}

    def get(self, request, school_id):
        qs = Invitation.objects.filter(school=request.school)
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        return paginate_list(request, qs, InvitationSerializer)

    def post(self, request, school_id):
        d = request.data
        role = d.get("role") or d.get("role_key")
        if not role:
            raise ApiError("validation_error", "role is required.", fields={"role": ["Required."]})
        expires = None
        if d.get("expires_at"):
            from django.utils.dateparse import parse_datetime
            expires = parse_datetime(d["expires_at"])
        inv, code, link = services.create_invitation(
            school=request.school, by=request.user, role_key=role, message=d.get("message", ""),
            contact=d.get("contact", ""), class_ids=d.get("class_ids"), subject_ids=d.get("subject_ids"),
            department=d.get("department", ""), expires_at=expires)
        # The secret code is shown ONCE, here.
        return Response({**InvitationSerializer(inv).data, "code": code, "link": link}, status=201)


class InvitationAction(SchoolView):
    perm = {"POST": "members.invitation.update"}

    def post(self, request, school_id, pk, action):
        inv = Invitation.objects.filter(pk=pk, school=request.school).first()
        if not inv:
            raise not_found()
        if action == "revoke":
            if inv.status != "PENDING":
                raise ApiError("conflict", "Only pending invitations can be revoked.", 409)
            inv.status = "REVOKED"
            inv.save(update_fields=["status", "updated_at"])
            audit("invitation.revoked", actor=request.user, school=request.school, obj=inv)
            return Response(InvitationSerializer(inv).data)
        if action == "resend":
            import secrets
            from datetime import timedelta
            code = secrets.token_urlsafe(9)
            inv.code_hash, inv.code_hint = services.hash_code(code), code[:3]
            inv.status, inv.expires_at = "PENDING", timezone.now() + timedelta(days=14)
            inv.save()
            audit("invitation.resent", actor=request.user, school=request.school, obj=inv)
            from django.conf import settings
            return Response({**InvitationSerializer(inv).data, "code": code, "link": f"{settings.FRONTEND_URL}/accept?code={code}"})
        raise not_found()


class MemberList(SchoolView):
    perm = {"GET": "members.member.view"}

    def get(self, request, school_id):
        qs = Membership.objects.filter(school=request.school).select_related("account").prefetch_related("roles")
        q = request.query_params.get("q")
        if q:
            qs = qs.filter(account__full_name__icontains=q) | qs.filter(account__member_number__icontains=q)
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        data = lambda page: [{"id": str(m.pk), "account_id": str(m.account_id), "member_number": m.account.member_number,
                              "full_name": m.account.full_name, "status": m.status, "roles": [r.key for r in m.roles.all()],
                              "joined_at": m.joined_at, "added_via": m.added_via} for m in page]
        from core.pagination import StandardPagination
        p = StandardPagination()
        page = p.paginate_queryset(qs.order_by("account__full_name"), request)
        return p.get_paginated_response(data(page))


ASSIGNABLE_ROLES = INVITABLE_ROLES | {"student", "parent"}


def _person_row(acc, mem):
    roles = [r.key for r in mem.roles.all()] if mem else []
    return {"account_id": str(acc.pk), "member_number": acc.member_number, "full_name": acc.full_name,
            "phone": acc.phone, "email": acc.email, "address": acc.address, "registered_at": acc.date_joined,
            "membership_id": str(mem.pk) if mem else None, "membership_status": mem.status if mem else None,
            "roles": roles, "state": "member" if (mem and roles and mem.status != "ARCHIVED") else "pending"}


class PeopleList(SchoolView):
    """Everybody who registered, with their role in this school. `state=pending` = registered but not yet given a role."""
    perm = {"GET": "members.member.view"}

    def get(self, request, school_id):
        from m01_identity.models import Account
        qs = Account.objects.filter(is_platform_owner=False)
        q = (request.query_params.get("q") or "").strip()
        if q:
            qs = qs.filter(models_Q(full_name__icontains=q) | models_Q(phone__icontains=q) |
                           models_Q(member_number__icontains=q) | models_Q(email__icontains=q))
        mems = {m.account_id: m for m in Membership.objects.filter(school=request.school).prefetch_related("roles")}
        want = request.query_params.get("state")
        role = request.query_params.get("role")
        rows = []
        for acc in qs.order_by("-date_joined"):
            row = _person_row(acc, mems.get(acc.pk))
            if want in ("pending", "member") and row["state"] != want:
                continue
            if role and role not in row["roles"]:
                continue
            rows.append(row)
        return paginate_list(request, rows)


def _target(request, account_id):
    from m01_identity.models import Account
    acc = Account.objects.filter(pk=account_id).first()
    if not acc or acc.is_platform_owner:
        raise not_found()
    if acc.pk == request.user.pk:
        raise ApiError("validation_error", "You cannot change your own role.")
    mem = Membership.objects.filter(account=acc, school=request.school).prefetch_related("roles").first()
    if mem and mem.roles.filter(key="principal").exists() and not request.user.is_platform_owner:
        raise forbidden("Only the platform owner can change a Principal.")
    return acc, mem


class PersonAssignRole(SchoolView):
    """Admin gives a registered person a role (for example Student -> Teacher). Their dashboard follows the role."""
    perm = {"POST": "members.member.update"}

    def post(self, request, school_id, account_id):
        key = (request.data.get("role_key") or "").strip()
        if key not in ASSIGNABLE_ROLES:
            raise ApiError("validation_error", "Choose a valid role.", fields={"role_key": ["Invalid role."]})
        acc, mem = _target(request, account_id)
        role = Role.objects.filter(school=request.school, key=key).first()
        if not role:
            raise ApiError("validation_error", "This role does not exist in the school.", fields={"role_key": ["Unknown."]})
        before = {"roles": [r.key for r in mem.roles.all()] if mem else [], "status": mem.status if mem else None}
        with bypass_tenancy():
            if mem is None:
                mem = Membership.objects.create(account=acc, school=request.school, added_via="admin_assignment")
            elif mem.status in ("ARCHIVED", "SUSPENDED") and request.data.get("reactivate", True):
                mem.status, mem.ended_at, mem.status_reason = "ACTIVE", None, ""
                mem.save()
            mem.roles.set([role])
        audit("membership.role_assigned", actor=request.user, school=request.school, obj=mem, before=before,
              after={"roles": [key], "status": mem.status}, reason=str(request.data.get("reason", ""))[:300])
        from core.notify import notify
        notify(acc, "membership.role_assigned", school=request.school, title=f"{request.school.name}: {role.name}",
               data={"school_id": str(request.school.pk), "role": key})
        return Response(_person_row(acc, Membership.objects.filter(pk=mem.pk).prefetch_related("roles").first()))


class PersonRevoke(SchoolView):
    """Take the role away: the person goes back to the waiting state (still registered, sees no modules)."""
    perm = {"POST": "members.member.update"}

    def post(self, request, school_id, account_id):
        acc, mem = _target(request, account_id)
        if mem is None:
            return Response(_person_row(acc, None))
        before = {"roles": [r.key for r in mem.roles.all()], "status": mem.status}
        with bypass_tenancy():
            mem.roles.clear()
            mem.status, mem.ended_at = "ARCHIVED", timezone.now()
            mem.status_reason = str(request.data.get("reason", ""))[:300]
            mem.save()
        audit("membership.role_revoked", actor=request.user, school=request.school, obj=mem, before=before,
              after={"roles": [], "status": "ARCHIVED"}, reason=mem.status_reason)
        return Response(_person_row(acc, Membership.objects.filter(pk=mem.pk).prefetch_related("roles").first()))


class MemberDetail(SchoolView):
    perm = {"GET": "members.member.view", "PATCH": "members.member.update"}

    def _get(self, request, pk):
        m = Membership.objects.filter(pk=pk, school=request.school).prefetch_related("roles").first()
        if not m:
            raise not_found()
        return m

    def get(self, request, school_id, pk):
        m = self._get(request, pk)
        return Response({"id": str(m.pk), "member_number": m.account.member_number, "full_name": m.account.full_name,
                         "status": m.status, "roles": [r.key for r in m.roles.all()], "joined_at": m.joined_at})

    def patch(self, request, school_id, pk):
        m = self._get(request, pk)
        before = {"roles": [r.key for r in m.roles.all()], "status": m.status}
        if "roles" in request.data:
            keys = request.data["roles"]
            roles = list(Role.objects.filter(school=request.school, key__in=keys))
            if len(roles) != len(set(keys)):
                raise ApiError("validation_error", "Unknown role.", fields={"roles": ["Unknown role."]})
            if "parent" in keys or "student" in keys:
                raise ApiError("validation_error", "Parent and Student roles come from Family Linking / Enrolment.")
            m.roles.set(roles)
        if "status" in request.data:
            to = request.data["status"]
            if to not in ("ACTIVE", "RESTRICTED", "SUSPENDED", "ARCHIVED"):
                raise ApiError("validation_error", "Invalid status.", fields={"status": ["Invalid."]})
            m.status, m.status_reason = to, request.data.get("reason", "")[:300]
            if to == "ARCHIVED":
                m.ended_at = timezone.now()
            m.save()
        audit("membership.updated", actor=request.user, school=request.school, obj=m, before=before,
              after={"roles": [r.key for r in m.roles.all()], "status": m.status}, reason=request.data.get("reason", ""))
        return Response({"id": str(m.pk), "status": m.status, "roles": [r.key for r in m.roles.all()]})


class MemberResetRequest(SchoolView):
    """School Admins can only FILE a request. Only the Owner can execute a reset."""
    perm = {"POST": "members.member.update"}

    def post(self, request, school_id, pk):
        m = Membership.objects.filter(pk=pk, school=request.school).select_related("account").first()
        if not m:
            raise not_found()
        from m01_identity.models import PasswordResetRequest
        PasswordResetRequest.objects.create(identifier=m.account.member_number, account=m.account, requested_by=request.user,
                                            school_id=request.school.pk, note=request.data.get("note", "")[:500])
        audit("password_reset.requested", actor=request.user, school=request.school, resource_type="Account",
              resource_id=m.account_id)
        return Response({"message": "Request sent to the platform owner."}, status=202)


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "key", "name", "permissions", "is_system", "description"]


class RoleList(SchoolView):
    perm = {"GET": "members.role.view", "POST": "members.role.create"}

    def get(self, request, school_id):
        return Response({"results": RoleSerializer(Role.objects.filter(school=request.school), many=True).data})

    def post(self, request, school_id):
        s = RoleSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if Role.objects.filter(school=request.school, key=s.validated_data["key"]).exists():
            raise ApiError("conflict", "A role with this key exists.", 409)
        r = s.save(school=request.school, created_by=request.user, is_system=False)
        audit("role.created", actor=request.user, school=request.school, obj=r, after=s.data)
        return Response(s.data, status=201)


class RoleDetail(SchoolView):
    perm = {"PATCH": "members.role.update", "DELETE": "members.role.archive"}

    def patch(self, request, school_id, pk):
        r = Role.objects.filter(pk=pk, school=request.school).first()
        if not r:
            raise not_found()
        before = RoleSerializer(r).data
        s = RoleSerializer(r, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        if r.is_system and "key" in s.validated_data and s.validated_data["key"] != r.key:
            raise ApiError("validation_error", "System role keys cannot change.")
        s.save()
        audit("role.updated", actor=request.user, school=request.school, obj=r, before=before, after=s.data)
        return Response(s.data)

    def delete(self, request, school_id, pk):
        r = Role.objects.filter(pk=pk, school=request.school).first()
        if not r:
            raise not_found()
        if r.is_system or r.memberships.exists():
            raise ApiError("conflict", "Role is system-defined or in use.", 409)
        r.archive(request.user)
        return Response(status=204)


# ---- platform-level (no school) -------------------------------------
class MyInvitations(APIView):
    def get(self, request):
        from django.db.models import Q
        qs = Invitation.objects.filter(status="PENDING", expires_at__gt=timezone.now()).filter(
            Q(target_account=request.user) | Q(claimed_by=request.user)).select_related("school")
        return Response({"results": InvitationSerializer(qs, many=True).data})


class ClaimInvitation(APIView):
    throttle_scope = "auth"

    def post(self, request):
        inv = services.claim_code(request.user, request.data.get("code", ""))
        return Response(InvitationSerializer(inv).data)


class RespondInvitation(APIView):
    def post(self, request, pk, action):
        inv = Invitation.objects.filter(pk=pk).select_related("school").first()
        if not inv:
            raise not_found()
        if action == "accept":
            m = services.accept_invitation(request.user, inv)
            return Response({"membership_id": str(m.pk), "school_id": str(inv.school_id)})
        if action == "decline":
            services.decline_invitation(request.user, inv)
            return Response({"status": "DECLINED"})
        raise not_found()
