from core.audit import audit
from core.registry import on_state

from . import accounting, services


@on_state("fees.payment", "VERIFIED")
def payment_verified(p, request):
    services.apply_payment(p, request.user)


@on_state("fees.payment", "REVERSED")
def payment_reversed(p, request):
    from django.db.models import Sum

    from .models import Payment
    if p.invoice_id:
        inv = p.invoice
        inv.paid_kobo = Payment.objects.filter(invoice=inv, state="VERIFIED").aggregate(s=Sum("amount_kobo"))["s"] or 0
        inv.state = "PARTIAL" if inv.paid_kobo else "ISSUED"
        inv.save()
        accounting.post(p.school, f"Reversal {p.number}", [("1100", p.amount_kobo, 0), ("1000", 0, p.amount_kobo)], "fees.payment_reversal", p.pk, user=request.user)


@on_state("fees.invoice", "ISSUED")
def invoice_issued(inv, request):
    services.issue_invoice(inv, request.user)


@on_state("fees.write_off", "APPROVED")
def writeoff_approved(w, request):
    inv = w.invoice
    inv.state = "WRITTEN_OFF"
    inv.save()
    accounting.post(w.school, f"Write-off {inv.number}", [("5200", w.amount_kobo, 0), ("1100", 0, w.amount_kobo)], "fees.write_off", w.pk, user=request.user)
    audit("fees.written_off", actor=request.user, school=w.school_id, obj=w)


@on_state("fees.refund", "PAID")
def refund_paid(r, request):
    accounting.post(r.school, f"Refund of {r.payment.number}", [("4000", r.amount_kobo, 0), ("1000", 0, r.amount_kobo)], "fees.refund", r.pk, user=request.user)
