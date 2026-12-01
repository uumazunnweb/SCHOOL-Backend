import secrets

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Student


@receiver(post_save, sender=Student)
def student_qr(sender, instance, created, **kw):
    if created and not instance.qr_token:
        Student.all_tenants.filter(pk=instance.pk).update(qr_token=secrets.token_urlsafe(24))
