from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection

from core.models import TenantModel


class Command(BaseCommand):
    help = "Install PostgreSQL Row-Level Security (second tenant-isolation layer). No-op unless ENABLE_RLS=true on PostgreSQL."

    def handle(self, *a, **k):
        if connection.vendor != "postgresql" or not settings.ENABLE_RLS:
            self.stdout.write("RLS skipped (needs PostgreSQL and ENABLE_RLS=true).")
            return
        tables = []
        for m in apps.get_models():
            if (issubclass(m, TenantModel) and not m._meta.abstract) or m._meta.label in ("core.NumberFormat", "core.NumberCounter"):
                tables.append(m._meta.db_table)
        with connection.cursor() as cur:
            for t in sorted(set(tables)):
                cur.execute(f'ALTER TABLE "{t}" ENABLE ROW LEVEL SECURITY')
                cur.execute(f'ALTER TABLE "{t}" FORCE ROW LEVEL SECURITY')
                cur.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{t}"')
                cur.execute(f"""CREATE POLICY tenant_isolation ON "{t}"
                    USING (school_id::text = current_setting('app.school_id', true) OR current_setting('app.bypass_rls', true) = 'on')
                    WITH CHECK (school_id::text = current_setting('app.school_id', true) OR current_setting('app.bypass_rls', true) = 'on')""")
        self.stdout.write(f"RLS applied to {len(set(tables))} tables.")
