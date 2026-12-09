from django.utils import timezone
from rest_framework.permissions import BasePermission

from .errors import ApiError, forbidden
from .permission_codes import merge_role_perms, scope_for


class Authed(BasePermission):
    """Default: authenticated, and not stuck on a forced password change."""
    def has_permission(self, request, view):
        if not request.user or not getattr(request.user, "is_authenticated", False):
            return False
        if getattr(request.user, "must_change_password", False) and not getattr(view, "allow_must_change", False):
            raise ApiError("must_change_password", "You must change your password before continuing.", 403)
        return True


class IsPlatformOwner(BasePermission):
    def has_permission(self, request, view):
        if not (request.user and getattr(request.user, "is_authenticated", False)):
            return False
        if getattr(request.user, "must_change_password", False) and not getattr(view, "allow_must_change", False):
            raise ApiError("must_change_password", "You must change your password before continuing.", 403)
        if not request.user.is_platform_owner:
            raise forbidden()
        return True


def resolve_access(request, school_id):
    """Returns (school, membership_or_None, perms dict, read_only_support). Cached on request."""
    cached = getattr(request, "_school_access", None)
    if cached and str(cached[0].pk) == str(school_id):
        return cached
    from core.tenancy import bypass_tenancy
    from m02_memberships.models import Membership
    from m03_school_registration.models import School
    school = School.objects.filter(pk=school_id).first()
    if not school:
        raise ApiError("not_found", "School not found.", 404)
    user = request.user
    with bypass_tenancy():
        membership = (Membership.objects.filter(account=user, school=school).prefetch_related("roles").first())
        if membership is None:
            # Owner "support access": read-only, time-limited, reason-recorded
            if user.is_platform_owner:
                from m04_owner_console.models import SupportAccess
                grant = SupportAccess.objects.filter(school=school, owner=user, revoked_at__isnull=True,
                                                     expires_at__gt=timezone.now()).first()
                if grant:
                    request._school_access = (school, None, {"*": "school"}, True)
                    return request._school_access
            raise forbidden("You are not a member of this school.")
        if membership.status in ("SUSPENDED", "ARCHIVED"):
            raise ApiError("membership_suspended", "Your access to this school is suspended.", 403)
        roles = list(membership.roles.all())
        wanted = request.headers.get("X-Active-Role")
        if wanted:
            picked = [r for r in roles if r.key == wanted]
            if not picked:
                raise forbidden("You do not hold that role in this school.")
            roles = picked
        perms = merge_role_perms([r.permissions for r in roles])
        if membership.status == "RESTRICTED":
            perms = merge_role_perms([r.permissions for r in roles], view_only=True)
    request._school_access = (school, membership, perms, False)
    return request._school_access


class SchoolAccess(BasePermission):
    """Membership + permission check for /s/{school_id}/... routes."""
    def has_permission(self, request, view):
        if not Authed().has_permission(request, view):
            return False
        school, membership, perms, support = resolve_access(request, view.kwargs["school_id"])
        if school.status != "ACTIVE" and not getattr(view, "allow_inactive_school", False):
            raise ApiError("school_not_active", "This school is not active.", 403)
        request.school, request.membership, request.perms, request.support_access = school, membership, perms, support
        code = view.get_permission_code(request) if hasattr(view, "get_permission_code") else None
        if code:
            scope = scope_for(perms, code)
            if scope is None:
                raise forbidden()
            if support and not code.endswith(".view"):
                raise forbidden("Support access is read-only.")
            request.scope = scope
            if support:
                _log_support_read(request, school)
        return True


def _log_support_read(request, school):
    if request.method == "GET":
        return


def has_perm(request, code) -> bool:
    return scope_for(getattr(request, "perms", {}) or {}, code) is not None
