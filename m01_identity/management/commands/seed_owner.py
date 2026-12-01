from django.conf import settings
from django.core.management.base import BaseCommand

from m01_identity.models import Account
from m01_identity.services import normalize_phone


class Command(BaseCommand):
    help = "Create the single Platform Owner from OWNER_EMAIL / OWNER_PHONE / OWNER_INITIAL_PASSWORD env vars."

    def handle(self, *a, **k):
        email, phone, pw = settings.OWNER_EMAIL, settings.OWNER_PHONE, settings.OWNER_INITIAL_PASSWORD
        if Account.objects.filter(is_platform_owner=True).exists():
            self.stdout.write("Platform owner already exists; nothing to do.")
            return
        if not (pw and (email or phone)):
            self.stdout.write("OWNER_* env vars not set; skipping owner seed.")
            return
        acc = Account.objects.create_account("Platform Owner", pw, email=email, phone=normalize_phone(phone) if phone else None,
                                             account_type="person", is_platform_owner=True, must_change_password=True)
        self.stdout.write(f"Platform owner created: {acc.member_number} (must change password at first login).")
