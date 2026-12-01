from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from core.audit import audit
from core.errors import ApiError
from core.numbers import next_number

from . import accounting


@transaction.atomic
def generate_invoices(school, user, structure, student_ids=None, due_date=None):
    """Structure -> one invoice per enrolled student in the structure's class (idempotent per student+term)."""
    from m08_students.models import Student

    from .models import FeeStructureItem, Invoice, InvoiceLine, StudentDiscount
    items = list(FeeStructureItem.objects.filter(structure=structure))
    if not items:
        raise ApiError("validation_error", "The fee structure has no items.")
    qs = Student.objects.filter(lifecycle="ENROLLED")
    if structure.school_class_id:
        qs = qs.filter(current_class_id=structure.school_class_id)
    if student_ids:
        qs = qs.filter(pk__in=student_ids)
    made = 0
    for s in qs:
        if Invoice.objects.filter(student=s, term=structure.term, session=structure.session).exclude(state__in=["CANCELLED"]).exists():
            continue
        gross = sum(i.amount for i in items)
        discount = 0
        for sd in StudentDiscount.objects.filter(student=s, state="APPROVED").filter(term__in=[structure.term, None]).select_related("discount"):
            d = sd.discount
            discount += int(gross * float(d.value) / 100) if d.kind in ("PERCENT", "SIBLING", "SCHOLARSHIP") and float(d.value) <= 100 else int(float(d.value))
        discount = min(discount, gross)
        inv = Invoice.objects.create(school=school, student=s, session=structure.session, term=structure.term, total_kobo=gross - discount, discount_kobo=discount,
                                     currency="NGN", state="DRAFT", due_date=due_date, created_by=user)
        for i in items:
            InvoiceLine.objects.create(school=school, invoice=inv, fee_type=i.fee_type, description=i.description or (i.fee_type.name if i.fee_type else ""), amount_kobo=i.amount, created_by=user)
        made += 1
    audit("fees.invoices_generated", actor=user, school=school.pk, obj=structure, after={"count": made})
    return made


def _recompute(inv):
    paid = inv.payment_set.filter(state="VERIFIED").aggregate(s=Sum("amount_kobo"))["s"] if hasattr(inv, "payment_set") else 0
    return paid or 0


def apply_payment(payment, user):
    """Verified payment -> receipt -> invoice balance -> ledger. Idempotent."""
    from .models import Invoice, Payment, Receipt
    if Receipt.objects.filter(payment=payment).exists():
        return Receipt.objects.get(payment=payment)
    school = payment.school
    with transaction.atomic():
        payment.verified_by = payment.verified_by or user
        payment.paid_at = payment.paid_at or timezone.now()
        payment.save()
        rec = Receipt.objects.create(school=school, payment=payment, student=payment.student, amount_kobo=payment.amount_kobo, issued_on=timezone.now().date(), created_by=user)
        if payment.invoice_id:
            inv = Invoice.objects.select_for_update().get(pk=payment.invoice_id)
            total_paid = Payment.objects.filter(invoice=inv, state="VERIFIED").aggregate(s=Sum("amount_kobo"))["s"] or 0
            inv.paid_kobo = total_paid
            inv.state = "PAID" if total_paid >= inv.total_kobo else ("PARTIAL" if total_paid > 0 else inv.state)
            inv.save()
            accounting.post(school, f"Fee payment {payment.number}", [("1000", payment.amount_kobo, 0), ("1100", 0, payment.amount_kobo)], "fees.payment", payment.pk, user=user)
        else:
            accounting.post(school, f"Unallocated payment {payment.number}", [("1000", payment.amount_kobo, 0), ("4000", 0, payment.amount_kobo)], "fees.payment", payment.pk, user=user)
        audit("fees.payment_verified", actor=user, school=school.pk, obj=payment, after={"amount_kobo": payment.amount_kobo, "receipt": rec.number})
    return rec


def issue_invoice(inv, user):
    inv.issued_on = timezone.now().date()
    inv.save(update_fields=["issued_on"])
    accounting.post(inv.school, f"Invoice {inv.number}", [("1100", inv.total_kobo, 0), ("4000", 0, inv.total_kobo)], "fees.invoice", inv.pk, user=user)
