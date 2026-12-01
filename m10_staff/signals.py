from django.utils import timezone

from core.audit import audit
from core.registry import on_state
from core.tenancy import bypass_tenancy


@on_state("staff.staff_record", "EXITED")
def staff_exited(obj, request):
    """Offboarding ends the membership but keeps all history."""
    if obj.account_id:
        from m02_memberships.models import Membership
        with bypass_tenancy():
            Membership.objects.filter(account=obj.account, school=obj.school).update(status="ARCHIVED", ended_at=timezone.now())
        audit("staff.offboarded", actor=request.user, school=obj.school_id, obj=obj)
