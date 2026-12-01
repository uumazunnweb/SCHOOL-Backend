"""Retention job: ONLY the Owner triggers it (POST /owner/retention/run). Archived records past policy are purged."""
from datetime import timedelta

from django.apps import apps
from django.utils import timezone

from core.audit import audit
from core.registry import REGISTRY
from core.tenancy import bypass_tenancy


def run(owner, dry_run=True):
    from m40_security.models import RetentionPolicy
    report = []
    with bypass_tenancy():
        for pol in RetentionPolicy.all_tenants.filter(enabled=True):
            spec = REGISTRY.get(pol.resource)
            if not spec:
                continue
            cutoff = timezone.now() - timedelta(days=pol.days)
            qs = spec.model.all_tenants.filter(school_id=pol.school_id, status="ARCHIVED", archived_at__lt=cutoff)
            if spec.resource == "documents.document":
                qs = qs.filter(legal_hold=False)
            n = qs.count()
            report.append({"school": str(pol.school_id), "resource": pol.resource, "eligible": n, "action": pol.action})
            if not dry_run and pol.action == "DELETE" and n:
                qs.delete()
                audit("retention.purged", actor=owner, school=pol.school_id, resource_type=pol.resource, after={"count": n}, scope="platform")
    return report
