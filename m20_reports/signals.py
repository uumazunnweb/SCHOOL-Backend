import secrets

from django.db.models.signals import post_save
from django.dispatch import receiver

from core.registry import on_state

from .models import Certificate, Transcript


@receiver(post_save, sender=Certificate)
@receiver(post_save, sender=Transcript)
def qr(sender, instance, created, **kw):
    if created and not instance.qr_token:
        sender.all_tenants.filter(pk=instance.pk).update(qr_token=secrets.token_urlsafe(18))


@on_state("reports.transcript", "ISSUED")
def issue_transcript(t, request):
    """Transcript = full history of locked/published results for the student's whole time at the school."""
    from django.utils import timezone

    from m19_results.models import SubjectResult
    rows = {}
    for sr in SubjectResult.objects.filter(student=t.student, sheet__state__in=["LOCKED", "PUBLISHED"]).select_related("subject", "term"):
        rows.setdefault(sr.term.name, []).append({"subject": sr.subject.name, "total": str(sr.total) if sr.total is not None else None, "grade": sr.grade})
    t.data, t.issued_on, t.signed_by = rows, timezone.now().date(), request.user
    t.save(update_fields=["data", "issued_on", "signed_by"])
