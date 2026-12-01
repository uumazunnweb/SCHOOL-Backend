from django.db.models.signals import post_save
from django.dispatch import receiver

from core.notify import notify
from core.registry import on_state

from .models import HealthProfile


@receiver(post_save, sender=HealthProfile)
def alert_flag(sender, instance, **kw):
    """Others only ever see an alert indicator, never the content."""
    from m08_students.models import Student
    flag = bool(instance.allergies or instance.conditions or instance.medications)
    Student.all_tenants.filter(pk=instance.student_id).update(has_medical_alert=flag)


@on_state("health.health_incident", "PARENT_NOTIFIED")
def notify_parents(inc, request):
    from m09_family.models import StudentGuardian
    for g in StudentGuardian.objects.filter(student=inc.student, state="LINKED").select_related("guardian_account"):
        if g.guardian_account:
            notify(g.guardian_account, "confidential", school=inc.school, priority="URGENT", data={"student_id": str(inc.student_id)})
