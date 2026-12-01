import json
import uuid

from django.db.models import Sum
from django.urls import path
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError, not_found
from core.numbers import next_number
from core.payments import GatewayError, PaystackGateway, get_gateway
from core.scope import apply_scope
from core.tenancy import bypass_tenancy, school_context
from m02_memberships.views import SchoolView

from . import services
from .models import FeeStructure, Invoice, Payment


class GenerateInvoices(SchoolView):
    perm = {"POST": "fees.invoice.create"}

    def post(self, request, school_id):
        fs = FeeStructure.objects.filter(pk=request.data.get("structure")).first()
        if not fs:
            raise not_found("Fee structure not found.")
        n = services.generate_invoices(request.school, request.user, fs, request.data.get("student_ids"), request.data.get("due_date"))
        return Response({"created_drafts": n, "note": "Invoices are DRAFT until issued (approval)."}, status=201)


class RecordPayment(SchoolView):
    """Manual (cash/bank/transfer/POS) payments start PENDING and need verification by accounts."""
    perm = {"POST": "fees.payment.create"}

    def post(self, request, school_id):
        inv = apply_scope(Invoice.objects.all(), Invoice, request.scope, request.user, "payer_account").filter(pk=request.data.get("invoice")).first()
        if not inv:
            raise not_found("Invoice not found.")
        amt = int(request.data.get("amount_kobo", 0))
        if amt <= 0 or amt > inv.total_kobo - inv.paid_kobo:
            raise ApiError("validation_error", "Amount must be above zero and not exceed the balance.", fields={"amount_kobo": ["Invalid amount."]})
        p = Payment.objects.create(school=request.school, invoice=inv, student=inv.student, amount_kobo=amt, method=request.data.get("method", "TRANSFER"), reference=request.data.get("reference", ""),
                                   payer_account=request.user, state="PENDING", created_by=request.user)
        audit("fees.payment_recorded", actor=request.user, school=request.school, obj=p)
        return Response({"id": str(p.pk), "number": p.number, "state": p.state}, status=201)


class OnlinePayment(SchoolView):
    """Starts a Paystack checkout. Verification comes from the signed webhook or an explicit verify call."""
    perm = {"POST": "fees.payment.create"}

    def post(self, request, school_id):
        inv = apply_scope(Invoice.objects.all(), Invoice, request.scope, request.user, "payer_account").filter(pk=request.data.get("invoice")).first()
        if not inv:
            raise not_found("Invoice not found.")
        amt = int(request.data.get("amount_kobo") or inv.total_kobo - inv.paid_kobo)
        ref = f"UMZ-{uuid.uuid4().hex[:16]}"
        p = Payment.objects.create(school=request.school, invoice=inv, student=inv.student, amount_kobo=amt, method="ONLINE", reference=ref, gateway="paystack", payer_account=request.user, state="PENDING", created_by=request.user)
        try:
            data = get_gateway().initialize(email=request.user.email or f"{request.user.member_number.lower()}@umazun.invalid", amount_kobo=amt, reference=ref,
                                            metadata={"school_id": str(request.school.pk), "payment_id": str(p.pk)})
        except GatewayError as e:
            p.state = "FAILED"
            p.save()
            raise ApiError("validation_error", f"Payment could not start: {e}")
        return Response({"payment_id": str(p.pk), "reference": ref, "authorization_url": data.get("authorization_url")}, status=201)


class VerifyOnline(SchoolView):
    perm = {"POST": "fees.payment.create"}

    def post(self, request, school_id, pk):
        p = Payment.objects.filter(pk=pk, gateway="paystack").first()
        if not p:
            raise not_found()
        if p.state == "VERIFIED":
            return Response({"state": p.state})
        try:
            r = get_gateway().verify(p.reference)
        except GatewayError as e:
            raise ApiError("validation_error", str(e))
        if r["success"] and r["amount_kobo"] == p.amount_kobo:
            p.state, p.raw = "VERIFIED", {"gateway": "verified"}
            p.save()
            services.apply_payment(p, request.user)
        else:
            p.state = "FAILED"
            p.save()
        return Response({"state": p.state})


class PaystackWebhook(APIView):
    """Signature-verified and idempotent: replaying an event never double-posts."""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        raw = request.body
        if not PaystackGateway.valid_signature(raw, request.headers.get("X-Paystack-Signature", "")):
            raise ApiError("forbidden", "Bad signature.", 403)
        ev = json.loads(raw or b"{}")
        if ev.get("event") != "charge.success":
            return Response({"ok": True})
        ref = ev["data"].get("reference")
        with bypass_tenancy():
            p = Payment.all_tenants.filter(reference=ref, gateway="paystack").first()
        if not p or p.state == "VERIFIED":
            return Response({"ok": True})
        with school_context(p.school_id):
            if ev["data"].get("amount") == p.amount_kobo:
                p.state = "VERIFIED"
                p.save()
                services.apply_payment(p, None)
        return Response({"ok": True})


class Statement(SchoolView):
    perm = {"GET": "fees.invoice.view"}

    def get(self, request, school_id, pk):
        from m08_students.models import Student
        s = apply_scope(Student.objects.all(), Student, request.scope, request.user, "account").filter(pk=pk).first()
        if not s:
            raise not_found()
        invs = Invoice.objects.filter(student=s).exclude(state__in=["CANCELLED", "DRAFT"])
        agg = invs.aggregate(t=Sum("total_kobo"), p=Sum("paid_kobo"))
        return Response({"student": f"{s.first_name} {s.last_name}", "total_kobo": agg["t"] or 0, "paid_kobo": agg["p"] or 0, "balance_kobo": (agg["t"] or 0) - (agg["p"] or 0), "currency": "NGN",
                         "invoices": [{"number": i.number, "total_kobo": i.total_kobo, "paid_kobo": i.paid_kobo, "state": i.state, "due_date": i.due_date} for i in invs]})


class TrialBalance(SchoolView):
    perm = {"GET": "fees.journal_entry.view"}

    def get(self, request, school_id):
        from .models import JournalLine, LedgerAccount
        rows = []
        for a in LedgerAccount.objects.all().order_by("code"):
            s = JournalLine.objects.filter(account=a).aggregate(d=Sum("debit_kobo"), c=Sum("credit_kobo"))
            rows.append({"code": a.code, "name": a.name, "module": a.module, "debit_kobo": s["d"] or 0, "credit_kobo": s["c"] or 0})
        return Response({"rows": rows, "balanced": sum(r["debit_kobo"] for r in rows) == sum(r["credit_kobo"] for r in rows)})


urlpatterns = [path("webhooks/paystack", PaystackWebhook.as_view())]
school_urlpatterns = [
    path("fees/generate-invoices", GenerateInvoices.as_view()),
    path("fees/pay/manual", RecordPayment.as_view()),
    path("fees/pay/online", OnlinePayment.as_view()),
    path("fees/pay/online/<uuid:pk>/verify", VerifyOnline.as_view()),
    path("fees/statements/<uuid:pk>", Statement.as_view()),
    path("fees/trial-balance", TrialBalance.as_view()),
]
