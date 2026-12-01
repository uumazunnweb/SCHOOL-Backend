from django.db.models import Sum
from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError, not_found
from m02_memberships.views import SchoolView
from m21_fees import accounting
from m23_inventory.services import move_stock

from .models import Sale, SaleLine


class CompleteSale(SchoolView):
    """Completes a sale: stock out (Inventory engine) + Sales ledger (separate from Fees). Never mixes with fee income."""
    perm = {"POST": "sales.sale.update"}

    def post(self, request, school_id, pk):
        sale = Sale.objects.filter(pk=pk).first()
        if not sale:
            raise not_found()
        if sale.state != "OPEN":
            raise ApiError("conflict", "Only open sales can be completed.", 409)
        lines = list(SaleLine.objects.filter(sale=sale).select_related("product"))
        if not lines or not sale.store_id:
            raise ApiError("validation_error", "A sale needs a store and at least one line.")
        total = 0
        cost = 0
        for ln in lines:
            total += int(ln.quantity * ln.unit_price_kobo) - ln.discount_kobo
            move_stock(request.school, sale.store, ln.product, "SOLD", ln.quantity, request.user, reference=sale.number)
            cost += int(ln.quantity * ln.product.cost_kobo)
        paid = int(request.data.get("paid_kobo", total))
        sale.total_kobo, sale.paid_kobo, sale.state, sale.completed_at, sale.method = total, paid, "COMPLETED", timezone.now(), request.data.get("method", sale.method)
        sale.save()
        accounting.post(request.school, f"Sale {sale.number}", [("1000", paid, 0), ("4100", 0, paid)] if paid == total else [("1000", paid, 0), ("1100", total - paid, 0), ("4100", 0, total)], "sales.sale", sale.pk, user=request.user)
        if cost:
            accounting.post(request.school, f"COGS {sale.number}", [("5000", cost, 0), ("1200", 0, cost)], "sales.cogs", sale.pk, user=request.user)
        audit("sales.completed", actor=request.user, school=request.school, obj=sale, after={"total_kobo": total})
        return Response({"number": sale.number, "total_kobo": total, "state": sale.state})


class DailySales(SchoolView):
    perm = {"GET": "sales.sale.view"}

    def get(self, request, school_id):
        day = request.query_params.get("date") or str(timezone.now().date())
        qs = Sale.objects.filter(state="COMPLETED", completed_at__date=day)
        by_prod = SaleLine.objects.filter(sale__in=qs).values("product__name").annotate(q=Sum("quantity")).order_by("-q")[:10]
        return Response({"date": day, "count": qs.count(), "total_kobo": qs.aggregate(s=Sum("total_kobo"))["s"] or 0, "top_products": list(by_prod)})


class CashUpCompute(SchoolView):
    perm = {"POST": "sales.cash_up.update"}

    def post(self, request, school_id, pk):
        from .models import CashUp
        c = CashUp.objects.filter(pk=pk).first()
        if not c:
            raise not_found()
        exp = Sale.objects.filter(cashier=c.cashier, state="COMPLETED", completed_at__date=c.date, method="CASH").aggregate(s=Sum("paid_kobo"))["s"] or 0
        c.expected_kobo, c.counted_kobo = exp, int(request.data.get("counted_kobo", c.counted_kobo))
        c.variance_kobo = c.counted_kobo - exp
        c.save()
        return Response({"expected_kobo": exp, "counted_kobo": c.counted_kobo, "variance_kobo": c.variance_kobo})


school_urlpatterns = [path("sales/sales/<uuid:pk>/complete", CompleteSale.as_view()), path("sales/daily", DailySales.as_view()), path("sales/cash-ups/<uuid:pk>/compute", CashUpCompute.as_view())]
urlpatterns = []
