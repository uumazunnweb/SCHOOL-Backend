import secrets

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from core.registry import on_state

from .models import Document


@receiver(post_save, sender=Document)
def doc_qr(sender, instance, created, **kw):
    if created and not instance.qr_token:
        Document.all_tenants.filter(pk=instance.pk).update(qr_token=secrets.token_urlsafe(18))


@on_state("documents.document", "VERIFIED")
def verified(d, request):
    d.verified_by, d.verified_at = request.user, timezone.now()
    d.verification_note = request.data.get("note", "")
    d.save(update_fields=["verified_by", "verified_at", "verification_note"])
