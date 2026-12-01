from django.apps import AppConfig


class Config(AppConfig):
    name = "m05_teachers_center"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from core.merge import register_merge_hook

        def hook(primary, secondary):
            from .models import TeacherProfile
            moved = []
            if not TeacherProfile.objects.filter(account=primary).exists():
                for t in TeacherProfile.objects.filter(account=secondary):
                    t.account = primary
                    t.save(update_fields=["account"])
                    moved.append(str(t.pk))
            return {"teacher_profiles": moved}
        register_merge_hook(hook)
