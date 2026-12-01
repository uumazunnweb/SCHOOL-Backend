from core.registry import on_state

from . import services


@on_state("payroll.pay_run", "CALCULATING")
def calculating(run, request):
    services.calculate(run, request.user)


@on_state("payroll.pay_run", "APPROVED")
def approved(run, request):
    services.ensure_approvable(run)      # human approval only; AI has no approve tool


@on_state("payroll.pay_run", "PROCESSED")
def processed(run, request):
    services.process(run, request.user)


@on_state("payroll.salary_advance", "APPROVED")
def adv(a, request):
    a.balance_kobo, a.state = a.amount_kobo, "REPAYING"
    a.save()
