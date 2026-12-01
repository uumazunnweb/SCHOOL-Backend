from django.db import transaction

from core.audit import audit
from core.errors import ApiError


@transaction.atomic
def move_stock(school, store, product, kind, qty, user=None, reference="", note=""):
    """Single entry point for every stock change (receive/issue/sold/adjust/transfer). Never negative."""
    from decimal import Decimal as D

    from .models import StockLevel, StockMovement
    qty = D(str(qty))
    sign = -1 if kind in ("ISSUE", "SOLD", "TRANSFER_OUT") else 1
    lvl, _ = StockLevel.objects.select_for_update().get_or_create(school=school, store=store, product=product)
    if kind == "ADJUST":
        delta = qty                    # signed adjustment
    else:
        if qty <= 0:
            raise ApiError("validation_error", "Quantity must be above zero.")
        delta = sign * qty
    if lvl.quantity + delta < 0:
        raise ApiError("conflict", f"Insufficient stock for {product.name} (have {lvl.quantity}).", 409)
    lvl.quantity += delta
    lvl.save()
    StockMovement.objects.create(school=school, store=store, product=product, kind=kind, quantity=qty, reference=reference[:80], note=note[:200], actor=user, created_by=user)
    if lvl.quantity <= product.reorder_level:
        from m35_command_center.models import Alert
        if not Alert.objects.filter(kind="stock", resource_type="Product", resource_id=str(product.pk), state="OPEN").exists():
            Alert.objects.create(school=school, kind="stock", severity="LOW" if lvl.quantity > 0 else "MEDIUM", title=f"Low stock: {product.name} ({lvl.quantity})", resource_type="Product", resource_id=str(product.pk))
    return lvl
