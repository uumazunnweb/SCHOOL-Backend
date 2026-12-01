from django.utils import timezone

from core.tasks import shared_task


@shared_task(name="m02_memberships.tasks.expire_invitations")
def expire_invitations():
    from .models import Invitation
    return Invitation.objects.filter(status="PENDING", expires_at__lt=timezone.now()).update(status="EXPIRED")
