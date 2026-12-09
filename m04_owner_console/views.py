import secrets
import string
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import AuditEvent, audit
from core.errors import ApiError, not_found
from core.merge import MERGE_HOOKS
from core.notify import notify
from core.pagination import StandardPagination, paginate_list
from core.permissions import IsPlatformOwner
from core.tenancy import bypass_tenancy
from m01_identity import services as idsvc
from m01_identity.models import Account, LoginEvent, PasswordResetRequest
from m02_memberships.models import Invitation, Membership
from m03_school_registration import services as appsvc
from m03_school_registration.models import School, SchoolApplication
from m03_school_registration.views import ApplicationSerializer

from .models import (
    MemberNote,
    MergeRecord,
    Plan,
    PlatformAnnouncement,
    PlatformInvoice,
    SchoolFeatureFlag,
    SchoolSubscription,
    SupportAccess,
    SupportTicket,
)


class OwnerView(APIView):
    permission_classes = [IsPlatformOwner]


class Overview(OwnerView):
    def get(self, request):
        with bypass_tenancy():
            schools = dict(School.objects.values_list("status").annotate(c=Count("id")))
            from m05_teachers_center.models import TeacherProfile, Vacancy
            return Response({
                "schools_by_status": schools,
                "applications_pending": SchoolApplication.objects.filter(status__in=["PENDING", "NEEDS_INFO"]).count(),
                "members": Account.objects.count(),
                "password_resets_pending": PasswordResetRequest.objects.filter(status="PENDING").count(),
                "teachers": TeacherProfile.objects.count(),
                "teachers_unverified": TeacherProfile.objects.filter(verified=False).count(),
                "open_vacancies": Vacancy.objects.filter(status="OPEN").count(),
                "failed_logins_24h": LoginEvent.objects.filter(success=False, created_at__gte=timezone.now() - timedelta(hours=24)).count(),
            })


class SchoolSer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = ["id", "school_number", "code", "name", "school_type", "level_types", "address", "state", "lga", "phone",
                  "email", "registration_number", "status", "settings", "suspended_reason", "created_at"]
        read_only_fields = ["id", "school_number", "code", "status", "suspended_reason", "created_at"]


class Schools(OwnerView):
    def get(self, request):
        qs = School.objects.all().order_by("-created_at")
        q, st = request.query_params.get("q"), request.query_params.get("status")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(school_number__icontains=q) | Q(code__icontains=q))
        if st:
            qs = qs.filter(status=st)
        return paginate_list(request, qs, SchoolSer)


class SchoolDetail(OwnerView):
    def get(self, request, pk):
        s = School.objects.filter(pk=pk).first()
        if not s:
            raise not_found()
        with bypass_tenancy():
            admins = Membership.objects.filter(school=s, roles__key__in=["principal", "school_admin"]).select_related("account").distinct()
            counts = Membership.objects.filter(school=s).values("status").annotate(c=Count("id"))
        sub = getattr(s, "subscription", None)
        return Response({**SchoolSer(s).data,
                         "admins": [{"member_number": m.account.member_number, "name": m.account.full_name} for m in admins],
                         "member_counts": {c["status"]: c["c"] for c in counts},
                         "subscription": {"plan": sub.plan.key if sub and sub.plan else None, "status": sub.status} if sub else None,
                         "application_id": str(s.application.pk) if hasattr(s, "application") else None})

    def patch(self, request, pk):
        s = School.objects.filter(pk=pk).first()
        if not s:
            raise not_found()
        before = SchoolSer(s).data
        ser = SchoolSer(s, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        audit("school.profile_edited", actor=request.user, school=s, obj=s, before=before, after=ser.data, scope="platform")
        return Response(ser.data)


class SchoolStatusAction(OwnerView):
    TARGET = {"suspend": "SUSPENDED", "restore": "ACTIVE", "archive": "ARCHIVED"}

    def post(self, request, pk, action):
        s = School.objects.filter(pk=pk).first()
        if not s or action not in self.TARGET:
            raise not_found()
        reason = request.data.get("reason", "")
        if action != "restore" and not reason:
            raise ApiError("validation_error", "A reason is required.", fields={"reason": ["Required."]})
        before = s.status
        s.status, s.suspended_reason = self.TARGET[action], reason[:300]
        s.save(update_fields=["status", "suspended_reason", "updated_at"])
        audit(f"school.{action}", actor=request.user, school=s, obj=s, before={"status": before},
              after={"status": s.status}, reason=reason, scope="platform")
        return Response(SchoolSer(s).data)


class SchoolAudit(OwnerView):
    """Platform-scope events about this school only (NOT its private internal audit)."""
    def get(self, request, pk):
        qs = AuditEvent.objects.filter(school_id=pk, scope="platform")
        return paginate_list(request, qs, AuditSer)


class AuditSer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = ["id", "scope", "school_id", "actor_label", "action", "resource_type", "resource_id", "before", "after",
                  "reason", "ip", "created_at"]


class MemberSer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["id", "member_number", "full_name", "email", "phone", "account_type", "status", "must_change_password",
                  "language", "date_joined", "last_login", "merged_into"]


class Members(OwnerView):
    def get(self, request):
        qs = Account.objects.all().order_by("-date_joined")
        q = request.query_params.get("q")
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) | Q(member_number__icontains=q))
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        return paginate_list(request, qs, MemberSer)


class MemberDetail(OwnerView):
    def get(self, request, pk):
        a = Account.objects.filter(pk=pk).first()
        if not a:
            raise not_found()
        with bypass_tenancy():
            mems = [{"school": m.school.name, "school_id": str(m.school_id), "status": m.status,
                     "roles": [r.key for r in m.roles.all()]} for m in Membership.objects.filter(account=a).select_related("school").prefetch_related("roles")]
        return Response({**MemberSer(a).data, "memberships": mems,
                         "login_history": [{"success": e.success, "ip": e.ip, "device": e.device, "at": e.created_at} for e in LoginEvent.objects.filter(account=a)[:20]],
                         "invitations": Invitation.objects.filter(target_account=a).count(),
                         "reset_history": list(PasswordResetRequest.objects.filter(account=a).values("status", "created_at", "executed_at")[:20]),
                         "notes": list(MemberNote.objects.filter(account=a).values("note", "created_at")[:50])})

    def patch(self, request, pk):
        a = Account.objects.filter(pk=pk).first()
        if not a:
            raise not_found()
        allowed = {k: v for k, v in request.data.items() if k in ("full_name", "language", "dob", "gender", "address", "bio", "account_type")}
        before = MemberSer(a).data
        for k, v in allowed.items():
            setattr(a, k, v)
        a.save()
        audit("member.profile_edited", actor=request.user, scope="platform", obj=a, before=before, after=MemberSer(a).data)
        return Response(MemberSer(a).data)


class MemberStatus(OwnerView):
    def post(self, request, pk):
        a = Account.objects.filter(pk=pk).first()
        to, reason = request.data.get("status"), request.data.get("reason", "")
        if not a:
            raise not_found()
        if to not in ("ACTIVE", "RESTRICTED", "SUSPENDED", "ARCHIVED") or not reason:
            raise ApiError("validation_error", "Valid status and reason are required.")
        if a.is_platform_owner:
            raise ApiError("conflict", "The platform owner cannot be changed here.", 409)
        before = a.status
        a.status = to
        a.save(update_fields=["status"])
        if to in ("SUSPENDED", "ARCHIVED"):
            idsvc.revoke_all_sessions(a)
        audit("member.status_changed", actor=request.user, scope="platform", obj=a, before={"status": before},
              after={"status": to}, reason=reason)
        return Response(MemberSer(a).data)


class MemberNotes(OwnerView):
    def post(self, request, pk):
        a = Account.objects.filter(pk=pk).first()
        if not a or not request.data.get("note"):
            raise ApiError("validation_error", "note is required.")
        n = MemberNote.objects.create(account=a, note=request.data["note"], author=request.user)
        audit("member.note_added", actor=request.user, scope="platform", obj=a)
        return Response({"id": str(n.pk)}, status=201)


class MemberMerge(OwnerView):
    """Merging is never automatic: Owner confirms two accounts are the same person. Reversible for 30 days."""
    def post(self, request, pk):
        primary = Account.objects.filter(pk=pk).first()
        secondary = Account.objects.filter(pk=request.data.get("other_id")).first()
        if not primary or not secondary or primary == secondary:
            raise ApiError("validation_error", "Two different accounts are required.")
        if request.data.get("confirm") is not True:
            raise ApiError("validation_error", "Confirmation required (confirm: true).")
        if primary.is_platform_owner or secondary.is_platform_owner:
            raise ApiError("conflict", "The owner account cannot be merged.", 409)
        snapshot = {"memberships": []}
        with bypass_tenancy():
            for m in Membership.objects.filter(account=secondary):
                if Membership.objects.filter(account=primary, school=m.school).exists():
                    continue
                m.account = primary
                m.save(update_fields=["account"])
                snapshot["memberships"].append(str(m.pk))
            for hook in MERGE_HOOKS:
                snapshot.update(hook(primary, secondary) or {})
        secondary.status, secondary.merged_into = "ARCHIVED", primary
        secondary.save(update_fields=["status", "merged_into"])
        idsvc.revoke_all_sessions(secondary)
        rec = MergeRecord.objects.create(primary=primary, secondary=secondary, snapshot=snapshot,
                                         reversible_until=timezone.now() + timedelta(days=30), performed_by=request.user)
        audit("member.merged", actor=request.user, scope="platform", obj=rec, after={"primary": primary.member_number,
              "secondary": secondary.member_number})
        return Response({"merge_id": str(rec.pk), "reversible_until": rec.reversible_until}, status=201)


class MemberUnmerge(OwnerView):
    def post(self, request, merge_id):
        rec = MergeRecord.objects.filter(pk=merge_id, status="MERGED").first()
        if not rec:
            raise not_found()
        if rec.reversible_until < timezone.now():
            raise ApiError("conflict", "The 30-day reversal window has passed.", 409)
        with bypass_tenancy():
            Membership.objects.filter(pk__in=rec.snapshot.get("memberships", [])).update(account=rec.secondary)
        rec.secondary.status, rec.secondary.merged_into = "ACTIVE", None
        rec.secondary.save(update_fields=["status", "merged_into"])
        rec.status = "REVERSED"
        rec.save(update_fields=["status"])
        audit("member.unmerged", actor=request.user, scope="platform", obj=rec)
        return Response({"status": "REVERSED"})


class Applications(OwnerView):
    def get(self, request):
        qs = SchoolApplication.objects.all().order_by("-created_at")
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        return paginate_list(request, qs, ApplicationSerializer)


class ApplicationDetailOwner(OwnerView):
    def get(self, request, pk):
        a = SchoolApplication.objects.filter(pk=pk).first()
        if not a:
            raise not_found()
        return Response({**ApplicationSerializer(a).data, "applicant": {"member_number": a.applicant.member_number,
                         "name": a.applicant.full_name}, "events": list(a.events.values("kind", "note", "created_at"))})


class ApplicationDecision(OwnerView):
    def post(self, request, pk, action):
        a = SchoolApplication.objects.filter(pk=pk).first()
        if not a:
            raise not_found()
        if action == "approve":
            s = appsvc.approve(a, request.user, request.data.get("grant_role", "school_admin"))
            return Response({"school_id": str(s.pk), "school_number": s.school_number, "code": s.code})
        if action == "reject":
            appsvc.reject(a, request.user, request.data.get("reason", ""))
        elif action == "request-info":
            appsvc.request_info(a, request.user, request.data.get("message", ""))
        else:
            raise not_found()
        return Response(ApplicationSerializer(a).data)


class PasswordResets(OwnerView):
    def get(self, request):
        qs = PasswordResetRequest.objects.all()
        if request.query_params.get("status"):
            qs = qs.filter(status=request.query_params["status"])
        data = lambda page: [{"id": str(r.pk), "identifier": r.identifier, "account_id": str(r.account_id) if r.account_id else None,
                              "member_number": r.account.member_number if r.account else None, "school_id": r.school_id,
                              "note": r.note, "status": r.status, "created_at": r.created_at} for r in page]
        p = StandardPagination()
        return p.get_paginated_response(data(p.paginate_queryset(qs.select_related("account"), request)))


class ExecuteReset(OwnerView):
    """Temporary password is returned ONCE. Nobody can read an existing password."""
    def post(self, request, pk):
        a = Account.objects.filter(pk=pk).first()
        if not a:
            raise not_found()
        reason = request.data.get("reason", "")
        if not reason:
            raise ApiError("validation_error", "A reason is required.", fields={"reason": ["Required."]})
        alphabet = string.ascii_letters + string.digits
        temp = "".join(secrets.choice(alphabet) for _ in range(12))
        a.set_password(temp)
        a.must_change_password, a.failed_attempts, a.locked_until = True, 0, None
        a.save(update_fields=["password", "must_change_password", "failed_attempts", "locked_until"])
        idsvc.revoke_all_sessions(a)
        PasswordResetRequest.objects.filter(account=a, status="PENDING").update(
            status="EXECUTED", executed_by=request.user, executed_at=timezone.now())
        audit("password.reset_by_owner", actor=request.user, scope="platform", obj=a, reason=reason,
              after={"target": a.member_number})
        notify(a, "password.reset")
        return Response({"temporary_password": temp, "must_change_password": True,
                         "warning": "Shown once. Share it securely."})


class DismissReset(OwnerView):
    def post(self, request, pk):
        PasswordResetRequest.objects.filter(pk=pk, status="PENDING").update(status="DISMISSED", executed_by=request.user,
                                                                          executed_at=timezone.now())
        audit("password_reset.dismissed", actor=request.user, scope="platform", resource_type="PasswordResetRequest", resource_id=pk)
        return Response(status=204)


class PlanSer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = "__all__"


class Plans(OwnerView):
    def get(self, request):
        return paginate_list(request, Plan.objects.all().order_by("price_kobo"), PlanSer)

    def post(self, request):
        s = PlanSer(data=request.data)
        s.is_valid(raise_exception=True)
        p = s.save()
        audit("plan.created", actor=request.user, scope="platform", obj=p)
        return Response(PlanSer(p).data, status=201)


class SchoolSubscriptionView(OwnerView):
    def get(self, request, pk):
        sub = SchoolSubscription.objects.filter(school_id=pk).first()
        flags = list(SchoolFeatureFlag.objects.filter(school_id=pk).values("key", "enabled"))
        return Response({"subscription": ({"plan": sub.plan.key if sub.plan else None, "status": sub.status,
                                           "period_start": sub.period_start, "period_end": sub.period_end} if sub else None),
                         "flags": flags, "invoices": list(PlatformInvoice.objects.filter(school_id=pk).values(
                             "number", "amount_kobo", "currency", "status", "due_date"))})

    def put(self, request, pk):
        school = School.objects.filter(pk=pk).first()
        if not school:
            raise not_found()
        plan = Plan.objects.filter(key=request.data.get("plan")).first()
        sub, _ = SchoolSubscription.objects.get_or_create(school=school)
        sub.plan, sub.status = plan, request.data.get("status", sub.status)
        sub.period_start, sub.period_end = request.data.get("period_start"), request.data.get("period_end")
        sub.save()
        for key, enabled in (request.data.get("flags") or {}).items():
            SchoolFeatureFlag.objects.update_or_create(school=school, key=key, defaults={"enabled": bool(enabled)})
        audit("subscription.updated", actor=request.user, school=school, scope="platform", obj=sub)
        return Response({"status": sub.status})


class PlatformAudit(OwnerView):
    def get(self, request):
        qs = AuditEvent.objects.filter(scope="platform")
        p = request.query_params
        for f, col in (("action", "action__icontains"), ("actor", "actor_label__icontains"), ("resource_type", "resource_type")):
            if p.get(f):
                qs = qs.filter(**{col: p[f]})
        return paginate_list(request, qs, AuditSer)


class SystemHealth(OwnerView):
    def get(self, request):
        from django.db import connection
        with connection.cursor() as c:
            c.execute("SELECT 1")
        from m37_automation.models import Notification
        from m39_integrations.models import OutboxEvent, WebhookDelivery
        with bypass_tenancy():
            return Response({"db": "ok", "outbox_pending": OutboxEvent.objects.filter(dispatched_at__isnull=True).count(),
                             "webhook_failures": WebhookDelivery.objects.filter(status="FAILED").count(),
                             "notifications_failed": Notification.objects.filter(delivery_status="FAILED").count()})


class SupportTickets(OwnerView):
    def get(self, request):
        return paginate_list(request, SupportTicket.objects.all().order_by("-created_at"), TicketSer)

    def patch(self, request):
        t = SupportTicket.objects.filter(pk=request.data.get("id")).first()
        if not t:
            raise not_found()
        t.status, t.owner_reply = request.data.get("status", t.status), request.data.get("reply", t.owner_reply)
        t.save()
        return Response(TicketSer(t).data)


class TicketSer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ["id", "school", "subject", "body", "status", "owner_reply", "created_at"]


class Announcements(OwnerView):
    def get(self, request):
        return paginate_list(request, PlatformAnnouncement.objects.all().order_by("-created_at"), AnnSer)

    def post(self, request):
        s = AnnSer(data=request.data)
        s.is_valid(raise_exception=True)
        a = s.save(created_by=request.user)
        audit("platform_announcement.created", actor=request.user, scope="platform", obj=a)
        return Response(AnnSer(a).data, status=201)


class AnnSer(serializers.ModelSerializer):
    class Meta:
        model = PlatformAnnouncement
        fields = ["id", "title", "body", "audience", "publish_at", "expires_at", "created_at"]


class SupportAccessCreate(OwnerView):
    """Time-limited, reason-recorded, read-only; shown in the school's private audit; Principal notified."""
    def post(self, request, pk):
        school = School.objects.filter(pk=pk).first()
        reason = (request.data.get("reason") or "").strip()
        minutes = min(int(request.data.get("duration_minutes", 60)), 24 * 60)
        if not school or len(reason) < 10:
            raise ApiError("validation_error", "A written reason (min 10 characters) is required.", fields={"reason": ["Too short."]})
        grant = SupportAccess.objects.create(school=school, owner=request.user, reason=reason,
                                             expires_at=timezone.now() + timedelta(minutes=minutes))
        audit("support_access.granted", actor=request.user, school=school, obj=grant, reason=reason,
              after={"expires_at": grant.expires_at})
        with bypass_tenancy():
            for m in Membership.objects.filter(school=school, roles__key="principal").select_related("account").distinct():
                notify(m.account, "confidential", school=school, body=f"Platform support access opened: {reason}")
        return Response({"id": str(grant.pk), "expires_at": grant.expires_at}, status=201)

    def delete(self, request, pk):
        SupportAccess.objects.filter(school_id=pk, owner=request.user, revoked_at__isnull=True).update(revoked_at=timezone.now())
        audit("support_access.revoked", actor=request.user, school=pk, resource_type="SupportAccess")
        return Response(status=204)


class TeachersAdmin(OwnerView):
    def get(self, request):
        from m05_teachers_center.models import TeacherProfile
        from m05_teachers_center.views import TeacherCard
        qs = TeacherProfile.objects.select_related("account").order_by("-created_at")
        if request.query_params.get("verified") in ("true", "false"):
            qs = qs.filter(verified=request.query_params["verified"] == "true")
        return paginate_list(request, qs, TeacherCard)


class TeacherModerate(OwnerView):
    def post(self, request, pk, action):
        from m05_teachers_center.models import TeacherProfile
        t = TeacherProfile.objects.filter(pk=pk).first()
        if not t:
            raise not_found()
        if action == "verify":
            t.verified, t.verified_at = True, timezone.now()
        elif action == "unverify":
            t.verified = False
        elif action == "hide":
            t.hidden_by_owner = True
        elif action == "restore":
            t.hidden_by_owner = False
        else:
            raise not_found()
        t.save()
        audit(f"teacher_profile.{action}", actor=request.user, scope="platform", obj=t, reason=request.data.get("reason", ""))
        return Response({"verified": t.verified, "hidden": t.hidden_by_owner})


class RetentionRun(OwnerView):
    """Only the Owner can run permanent deletion. dry_run by default."""
    def post(self, request):
        from m40_security.retention import run
        dry = request.data.get("dry_run", True) is not False
        if not dry and request.data.get("confirm") != "DELETE":
            raise ApiError("validation_error", "Send confirm: 'DELETE' to purge for real.")
        return Response({"dry_run": dry, "report": run(request.user, dry_run=dry)})
