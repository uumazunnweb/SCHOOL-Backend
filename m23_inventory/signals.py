from core.registry import on_state

from .services import move_stock


@on_state("inventory.stock_transfer", "RECEIVED")
def transfer_received(t, request):
    from .models import Product
    for ln in t.lines or []:
        p = Product.objects.get(pk=ln["product"])
        move_stock(t.school, t.from_store, p, "TRANSFER_OUT", ln["qty"], request.user, reference=str(t.pk))
        move_stock(t.school, t.to_store, p, "TRANSFER_IN", ln["qty"], request.user, reference=str(t.pk))


@on_state("inventory.purchase_request", "RECEIVED")
def purchase_received(pr, request):
    from .models import Product
    for ln in pr.lines or []:
        move_stock(pr.school, pr.store, Product.objects.get(pk=ln["product"]), "RECEIVE", ln["qty"], request.user, reference=pr.number)


@on_state("inventory.stock_count", "APPROVED")
def count_approved(c, request):
    from .models import StockCountLine, StockLevel
    for ln in StockCountLine.objects.filter(count=c):
        cur = StockLevel.objects.filter(store=c.store, product=ln.product).first()
        have = cur.quantity if cur else 0
        diff = ln.counted - have
        if diff:
            move_stock(c.school, c.store, ln.product, "ADJUST", diff, request.user, reference=f"count:{c.pk}", note="stock count variance")
