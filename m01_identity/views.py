from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError
from core.pagination import paginate_list
from core.permissions import Authed

from . import services
from .models import Account, LoginEvent, PasswordResetRequest, RefreshSession
from .serializers import (LoginEventSerializer, LoginSerializer, ProfileUpdateSerializer, RegisterSerializer,
                          SessionSerializer, UserSerializer)


def _ctx(request):
    return {"device": request.META.get("HTTP_USER_AGENT", "")[:255], "ip": request.META.get("REMOTE_ADDR")}


class AuthThrottle(ScopedRateThrottle):
    scope = "auth"


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth"

    def post(self, request):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        acc = services.register_account(**s.validated_data)
        tokens = services.issue_tokens(acc, **_ctx(request))
        return Response({**tokens, "user": UserSerializer(acc).data, "must_change_password": False,
                         "next": "personal_home"}, status=201)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth"

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        acc = services.login(s.validated_data["identifier"], s.validated_data["password"], **_ctx(request))
        tokens = services.issue_tokens(acc, **_ctx(request))
        from m02_memberships.services import membership_summaries
        return Response({**tokens, "user": UserSerializer(acc).data, "memberships": membership_summaries(acc),
                         "must_change_password": acc.must_change_password})


class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth"

    def post(self, request):
        acc, tokens = services.refresh(request.data.get("refresh"), **_ctx(request))
        return Response({**tokens, "user": UserSerializer(acc).data})


class LogoutView(APIView):
    allow_must_change = True

    def post(self, request):
        RefreshSession.objects.filter(pk=request.session_id).update(revoked_at=timezone.now())
        return Response(status=204)


class ChangePasswordView(APIView):
    allow_must_change = True

    def post(self, request):
        cur, new = request.data.get("current_password", ""), request.data.get("new_password", "")
        if not request.user.check_password(cur):
            raise ApiError("validation_error", "Current password is incorrect.", fields={"current_password": ["Incorrect."]})
        services.validate_password(new, email=request.user.email, phone=request.user.phone)
        if cur == new:
            raise ApiError("validation_error", "Choose a different password.", fields={"new_password": ["Must differ."]})
        u = request.user
        u.set_password(new)
        u.must_change_password = False
        u.save(update_fields=["password", "must_change_password"])
        RefreshSession.objects.filter(account=u, revoked_at__isnull=True).exclude(pk=request.session_id).update(
            revoked_at=timezone.now())
        audit("account.password_changed", actor=u, scope="platform", obj=u)
        return Response({"ok": True})


class MeView(APIView):
    allow_must_change = True

    def get(self, request):
        from m02_memberships.services import membership_summaries
        return Response({**UserSerializer(request.user).data, "memberships": membership_summaries(request.user),
                         "views": [m["view_keys"] for m in membership_summaries(request.user)]})

    def patch(self, request):
        s = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        before = UserSerializer(request.user).data
        s.save()
        audit("account.profile_updated", actor=request.user, scope="platform", obj=request.user, before=before)
        return Response(UserSerializer(request.user).data)


class SessionsView(APIView):
    def get(self, request):
        qs = RefreshSession.objects.filter(account=request.user, revoked_at__isnull=True, expires_at__gt=timezone.now())
        return Response({"results": SessionSerializer(qs, many=True).data,
                         "login_history": LoginEventSerializer(LoginEvent.objects.filter(account=request.user)[:30], many=True).data})


class SessionDetailView(APIView):
    def delete(self, request, pk):
        RefreshSession.objects.filter(pk=pk, account=request.user).update(revoked_at=timezone.now())
        return Response(status=204)


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth"

    def post(self, request):
        ident = (request.data.get("identifier") or "").strip()[:200]
        acc = None
        if ident:
            try:
                acc = Account.objects.filter(email=ident.lower()).first() if "@" in ident else \
                    Account.objects.filter(phone=services.normalize_phone(ident)).first()
            except ApiError:
                acc = None
            PasswordResetRequest.objects.create(identifier=ident, account=acc, note=(request.data.get("note") or "")[:500])
        return Response({"message": "If this account exists, the platform owner has been asked to help you."}, status=202)


class HomeView(APIView):
    allow_must_change = False

    def get(self, request):
        from m02_memberships.models import Invitation
        from m02_memberships.services import membership_summaries
        from m03_school_registration.models import SchoolApplication
        from m05_teachers_center.models import TeacherProfile
        u = request.user
        tp = TeacherProfile.objects.filter(account=u).first()
        apps = SchoolApplication.objects.filter(applicant=u).exclude(status="REJECTED").values("id", "school_name", "status")
        return Response({
            "profile": UserSerializer(u).data, "member_number": u.member_number,
            "memberships": membership_summaries(u),
            "pending_invitations": Invitation.objects.filter(status="PENDING", target_account=u).count()
                                   + Invitation.objects.filter(status="PENDING", claimed_by=u).exclude(target_account=u).count(),
            "pending_school_applications": list(apps),
            "teacher_profile": ({"id": str(tp.pk), "headline": tp.headline, "listing": tp.listing, "verified": tp.verified} if tp else None),
            "shortcuts": ["enter_invitation_code", "register_school", "teachers_center_profile", "vacancies", "my_family"],
        })
