from django.apps import AppConfig


class Config(AppConfig):
    name = "m35_command_center"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from core.registry import register

        from .spec import SPECS
        for s in SPECS:
            register(s)
        try:
            from . import signals  # noqa: F401
        except ImportError:
            pass
