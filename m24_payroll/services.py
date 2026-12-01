from decimal import Decimal as D

from django.db import transaction
from django.utils import timezone

from core.audit import audit
from core.errors import ApiError
from m21_fees import accounting


def _items_total(items, gross):
    t = 0
    for i in items or []:
        if "amount_kobo" in i:
            t += int(i["amount_kobo"])
        elif "percent" in i:
            t += int(gross * float(i["percent"]) / 100)
    return t


@transaction.atomic
def calculate(run, user):
    """Staff data + salary structure + approved leave/overtime/advances -> gross/net + validation flags (nothing approved here)."""
    from m10_staff.models import LeaveRequest, StaffRecord

    from .models import OvertimeRecord, PayRun, PayRunLine, SalaryAdvance, StaffSalary
    PayRunLine.objects.filter(run=run).delete()
    prev = PayRun.objects.filter(state__in=["PAID", "LOCKED", "PROCESSED"]).exclude(pk=run.pk).order_by("-created_at").first()
    prev_net = {str(l.staff_id): l.net_kobo for l in PayRunLine.objects.filter(run=prev)} if prev else {}
    g_tot = d_tot = n_tot = 0
    seen = set()
    for sal in StaffSalary.objects.select_related("staff").filter(staff__state="ACTIVE"):
        if sal.staff_id in seen:
            continue                      # duplicate payroll protection
        seen.add(sal.staff_id)
        flags = []
        allowances = _items_total(sal.allowances, sal.basic_kobo)
        ot = sum(int(o.hours * o.rate_kobo) for o in OvertimeRecord.objects.filter(staff=sal.staff, state="APPROVED"))
        gross = sal.basic_kobo + allowances + ot
        ded = _items_total(sal.deductions, gross)
        for adv in SalaryAdvance.objects.filter(staff=sal.staff, state="REPAYING", balance_kobo__gt=0):
            ded += min(adv.balance_kobo, adv.amount_kobo // max(adv.months, 1))
        unpaid = LeaveRequest.objects.filter(staff=sal.staff, state="APPROVED", leave_type__paid=False).count()
        if unpaid:
            flags.append("unpaid_leave_needs_configured_rule")
        net = gross - ded
        if sal.basic_kobo <= 0:
            flags.append("missing_salary")
        if net < 0:
            flags.append("negative_net")
        if not sal.bank_name or not sal.account_no:
            flags.append("missing_bank_details")
        p = prev_net.get(str(sal.staff_id))
        var = {"previous_net_kobo": p, "diff_kobo": net - p} if p is not None and p != net else {}
        if p and abs(net - p) > 0.2 * p:
            flags.append("unusual_change")
        PayRunLine.objects.create(school=run.school, run=run, staff=sal.staff, gross_kobo=gross, deductions_kobo=ded, net_kobo=net, previous_net_kobo=p or 0, variance=var, flags=flags,
                                  state="REVIEW" if flags else "READY", created_by=user)
        g_tot += gross
        d_tot += ded
        n_tot += net
    run.gross_kobo, run.deductions_kobo, run.net_kobo, run.staff_count = g_tot, d_tot, n_tot, len(seen)
    run.save()
    audit("payroll.calculated", actor=user, school=run.school_id, obj=run, after={"staff": len(seen), "net_kobo": n_tot})


def ensure_approvable(run):
    from .models import PayRunLine
    bad = [l for l in PayRunLine.objects.filter(run=run) if {"negative_net", "missing_salary"} & set(l.flags)]
    if bad:
        raise ApiError("validation_error", f"{len(bad)} payroll record(s) have blocking issues (negative net / missing salary). Fix before approval.")
    if not PayRunLine.objects.filter(run=run).exists():
        raise ApiError("validation_error", "Calculate the payroll first.")


def process(run, user):
    from .models import PayRunLine, Payslip, SalaryAdvance
    from core.numbers import next_number  # noqa: F401
    for l in PayRunLine.objects.filter(run=run).select_related("staff"):
        Payslip.objects.get_or_create(school=run.school, line=l, defaults={"staff": l.staff, "created_by": user})
        for adv in SalaryAdvance.objects.filter(staff=l.staff, state="REPAYING", balance_kobo__gt=0):
            adv.balance_kobo -= min(adv.balance_kobo, adv.amount_kobo // max(adv.months, 1))
            if adv.balance_kobo <= 0:
                adv.state = "CLEARED"
            adv.save()
    accounting.post(run.school, f"Payroll {run.period}", [("5100", run.gross_kobo, 0), ("1000", 0, run.net_kobo)] + ([("2000", 0, run.deductions_kobo)] if run.deductions_kobo else []), "payroll.run", run.pk, user=user)
