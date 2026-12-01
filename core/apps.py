from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    name = "core"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from .audit import install_audit_triggers
        post_migrate.connect(install_audit_triggers, sender=self)
