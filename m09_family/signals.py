from core.audit import audit
from core.notify import notify
from core.registry import on_state
from core.tenancy import bypass_tenancy


def ensure_parent_access(school, account, student, by=None):
    """Linking a guardian gives them the 'parent' membership in THIS school only + a per-school PortalAccess."""
    from m02_memberships.models import Membership, Role

    from .models import PortalAccess
    with bypass_tenancy():
        role = Role.all_tenants.get(school=school, key="parent")
        mem, _ = Membership.objects.get_or_create(account=account, school=school, defaults={"added_via": "family_link"})
        if mem.status == "ARCHIVED":
            mem.status = "ACTIVE"
            mem.save(update_fields=["status"])
        mem.roles.add(role)
    PortalAccess.objects.get_or_create(school=school, account=account, defaults={"portal_enabled": True, "parent_access": True, "level": "ACTIVE", "created_by": by})


@on_state("family.link_request", "APPROVED")
def link_request_approved(obj, request):
    from .models import LinkHistory, StudentGuardian
    if not obj.student_id or not obj.requester_id:
        return
    g, _ = StudentGuardian.objects.get_or_create(school=obj.school, student_id=obj.student_id, guardian_account=obj.requester,
                                                 defaults={"relationship": (obj.relationship or "GUARDIAN").upper(), "permissions": {}})
    g.state, g.verified_by = "LINKED", request.user
    g.save()
    ensure_parent_access(obj.school, obj.requester, obj.student, request.user)
    LinkHistory.objects.create(school=obj.school, student_id=obj.student_id, family_account=obj.requester, event="linked", detail={"by": str(request.user.pk)}, created_by=request.user)
    audit("family.linked", actor=request.user, school=obj.school_id, obj=g)
    notify(obj.requester, "link.approved", school=obj.school, title=f"{obj.student.first_name} has been linked to your family account.")


@on_state("family.student_guardian", "LINKED")
def guardian_linked(obj, request):
    if obj.guardian_account_id:
        ensure_parent_access(obj.school, obj.guardian_account, obj.student, request.user)


@on_state("family.student_guardian", "REMOVED")
def guardian_removed(obj, request):
    from .models import LinkHistory
    LinkHistory.objects.create(school=obj.school, student_id=obj.student_id, family_account=obj.guardian_account, event="relationship_removed", detail={"reason": request.data.get("reason", "")}, created_by=request.user)
    audit("family.link_removed", actor=request.user, school=obj.school_id, obj=obj, reason=request.data.get("reason", ""))  # Remove link != delete student
