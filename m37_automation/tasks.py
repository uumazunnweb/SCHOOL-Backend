"""Automation engine: rules (trigger -> condition -> action) + built-in school rules. Safe to run repeatedly."""
from datetime import timedelta

from django.utils import timezone

from core.tasks import shared_task
from core.tenancy import bypass_tenancy, school_context


@shared_task(name="m37_automation.tasks.deliver_pending")
def deliver_pending():
    from .models import Notification
    from .services import deliver
    n = 0
    with bypass_tenancy():
        for note in Notification.objects.filter(delivery_status__in=["PENDING", "FAILED"], created_at__gte=timezone.now() - timedelta(days=2))[:200]:
            if note.deliveries.filter(status="FAILED").count() >= 3:
                continue
            deliver(note)
            n += 1
    return n


def _alert(school, kind, severity, title, rtype="", rid="", detail=""):
    from m35_command_center.models import Alert
    if Alert.objects.filter(kind=kind, resource_type=rtype, resource_id=str(rid), state="OPEN").exists():
        return False
    Alert.objects.create(school=school, kind=kind, severity=severity, title=title[:200], detail=detail, resource_type=rtype, resource_id=str(rid))
    return True


def run_builtin_rules(school):
    """Rules every school gets (configurable via AutomationRule enabled flags)."""
    from m21_fees.models import Invoice
    from m26_documents.models import Document
    from m30_assets.models import MaintenanceSchedule
    from m19_results.models import ResultSheet
    from m06_foundation.models import Term
    from m25_communication.models import Request
    from core.notify import notify
    today = timezone.now().date()
    out = {"fees_overdue": 0, "docs_expiring": 0, "maintenance_due": 0, "result_deadline": 0, "sla_overdue": 0}
    for inv in Invoice.objects.filter(state__in=["ISSUED", "PARTIAL"], due_date__lt=today):
        inv.state = "OVERDUE"
        inv.save(update_fields=["state"])
        out["fees_overdue"] += 1
    if Invoice.objects.filter(state="OVERDUE").exists():
        _alert(school, "fees", "MEDIUM", f"{Invoice.objects.filter(state='OVERDUE').count()} overdue invoices", "Invoice", "overdue")
    for d in Document.objects.filter(expires_on__isnull=False, expires_on__lte=today + timedelta(days=30)).exclude(state__in=["EXPIRED", "ARCHIVED_DOC"]):
        if d.expires_on < today:
            d.state = "EXPIRED"
            d.save(update_fields=["state"])
        _alert(school, "documents", "LOW", f"Document '{d.title}' expires {d.expires_on}", "Document", d.pk)
        out["docs_expiring"] += 1
    for m in MaintenanceSchedule.objects.filter(active=True, next_due__lte=today):
        _alert(school, "maintenance", "MEDIUM", f"Maintenance due: {m.task}", "MaintenanceSchedule", m.pk)
        out["maintenance_due"] += 1
    term = Term.objects.filter(is_current=True).first()
    if term and term.result_deadline and term.result_deadline <= today + timedelta(days=3):
        pend = ResultSheet.objects.filter(term=term).exclude(state__in=["SUBMITTED", "UNDER_REVIEW", "APPROVED", "LOCKED", "PUBLISHED"])
        if pend.exists():
            _alert(school, "results", "HIGH" if term.result_deadline < today else "MEDIUM", f"{pend.count()} result sheets not submitted (deadline {term.result_deadline})", "Term", term.pk)
            out["result_deadline"] = pend.count()
    for r in Request.objects.filter(state__in=["SUBMITTED", "RECEIVED", "UNDER_REVIEW", "NEEDS_INFORMATION"], sla_due__lt=timezone.now()):
        r.escalation_level += 1
        r.save(update_fields=["escalation_level"])
        _alert(school, "requests", "HIGH", f"Request {r.number} is past its SLA", "Request", r.pk)
        if r.assigned_to:
            notify(r.assigned_to, "request.overdue", school=school, title=f"Request {r.number} is overdue", priority="IMPORTANT")
        out["sla_overdue"] += 1
    return out


def run_custom_rules(school):
    from .models import AutomationRule, AutomationRun
    ran = 0
    for rule in AutomationRule.objects.filter(enabled=True):
        if rule.last_run_at and rule.cooldown_hours and rule.last_run_at > timezone.now() - timedelta(hours=rule.cooldown_hours):
            continue
        try:
            from .rules import evaluate
            detail = evaluate(school, rule)
            AutomationRun.objects.create(school=school, rule=rule, state="OK", detail=detail)
        except Exception as e:
            AutomationRun.objects.create(school=school, rule=rule, state="FAILED", detail={"error": str(e)[:200]})
        rule.last_run_at = timezone.now()
        rule.save(update_fields=["last_run_at"])
        ran += 1
    return ran


@shared_task(name="m37_automation.tasks.tick")
def tick():
    from m03_school_registration.models import School
    with bypass_tenancy():
        schools = list(School.objects.filter(status="ACTIVE"))
    result = {}
    for s in schools:
        with school_context(s.pk):
            result[str(s.pk)] = {"builtin": run_builtin_rules(s), "custom": run_custom_rules(s)}
    return result
