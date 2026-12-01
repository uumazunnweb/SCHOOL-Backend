from datetime import timedelta

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from core.audit import audit
from core.notify import notify
from core.registry import on_state

from . import services
from .models import EmergencyAck, EmergencyAlert, Request


@receiver(post_save, sender=Request)
def request_created(sender, instance, created, **kw):
    """Smart workflow: SLA deadline + automatic assignment to the category's department/assignee."""
    if not created:
        return
    cat = instance.category
    upd = {}
    if cat:
        if cat.sla_hours:
            upd["sla_due"] = timezone.now() + timedelta(hours=cat.sla_hours)
        if cat.default_assignee_id and not instance.assigned_to_id:
            upd["assigned_to_id"] = cat.default_assignee_id
        if cat.department_id and not instance.department_id:
            upd["department_id"] = cat.department_id
    if upd:
        Request.all_tenants.filter(pk=instance.pk).update(**upd)
    if upd.get("assigned_to_id"):
        from m01_identity.models import Account
        notify(Account.objects.get(pk=upd["assigned_to_id"]), "request.assigned", school=instance.school, title=f"New request {instance.number}")


@on_state("communication.announcement", "SENT")
def announcement_sent(a, request):
    n = services.deliver_announcement(a, request.user)
    audit("announcement.sent", actor=request.user, school=a.school_id, obj=a, after={"recipients": n})


@on_state("communication.emergency_alert", "SENT")
def emergency_sent(al, request):
    people = services.resolve_audience(al.school, al.audience)
    for acc in people.values():
        notify(acc, "emergency", school=al.school, message=al.message, title=al.title, body=al.message, data={"alert_id": str(al.pk), "needs_ack": True}, priority="URGENT")
    al.sent_at, al.sent_by, al.recipients_count = timezone.now(), request.user, len(people)
    al.save(update_fields=["sent_at", "sent_by", "recipients_count"])
    audit("emergency.sent", actor=request.user, school=al.school_id, obj=al, after={"recipients": len(people)})
