"""Create (or repair) THE one school of this installation. Idempotent: safe to run on every deploy.

Name comes from the SCHOOL_NAME setting (default DARUSSAHABA). The Platform Owner (admin) becomes the school's
Principal, so the admin logs in once and sees the school. No passwords are handled here."""
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core import numbers
from core.models import NumberFormat
from core.tenancy import bypass_tenancy
from m01_identity.models import Account
from m02_memberships.models import Membership
from m02_memberships.templates import seed_roles
from m03_school_registration.models import SETUP_STEPS, School, SetupState


class Command(BaseCommand):
    help = "Create the single school (SCHOOL_NAME) if it does not exist, activate it, and make the Owner its Principal."

    @transaction.atomic
    def handle(self, *a, **k):
        name = (settings.SCHOOL_NAME or "DARUSSAHABA").strip()
        with bypass_tenancy():
            school = School.objects.order_by("created_at").first()
            if school is None:
                code = next(c for c in numbers.school_code_candidates(name) if not School.objects.filter(code=c).exists())
                school = School.objects.create(
                    school_number=numbers.school_number(settings.APP_PREFIX), code=code, name=name, status="ACTIVE",
                    school_type="both", state="Kebbi",
                    settings={"language": "ha", "currency": "NGN", "timezone": "Africa/Lagos"})
                self.stdout.write(f"School created: {school.name} ({school.code})")
            else:
                changed = []
                if school.name != name:
                    school.name = name
                    changed.append("name")
                if school.status != "ACTIVE":
                    school.status = "ACTIVE"
                    changed.append("status")
                if changed:
                    school.save()
                    self.stdout.write(f"School updated: {', '.join(changed)}")
            roles = seed_roles(school)
            for key, (pattern, padding, yearly) in numbers.DEFAULT_FORMATS.items():
                NumberFormat.objects.get_or_create(school=school, key=key,
                                                   defaults={"pattern": pattern, "padding": padding, "reset_yearly": yearly})
            st, _ = SetupState.objects.get_or_create(school=school)
            if not st.activated_at:
                st.steps = {s: {"status": "DONE", "data": {}} for s in SETUP_STEPS}
                st.activated_at, st.current_step = timezone.now(), "activate"
                st.save()
            owner = Account.objects.filter(is_platform_owner=True).first()
            if owner:
                mem, created = Membership.objects.get_or_create(account=owner, school=school,
                                                                defaults={"added_via": "owner_seed"})
                if created or not mem.roles.filter(key="principal").exists():
                    mem.roles.add(roles["principal"])
                    self.stdout.write("Owner is now Principal of the school.")
        self.stdout.write(f"Single school ready: {school.name} id={school.pk}")
