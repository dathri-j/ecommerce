"""Order lifecycle + inventory consistency. All stock changes use atomic conditional UPDATEs
(`WHERE available_stock >= qty`) inside transactions, so two buyers can never take the last unit."""
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from accounts.models import notify
from cart.services import cart_lines, compute_totals
from coupons.models import CouponUsage, validate_coupon
from products.models import Inventory
from .models import Order, OrderEvent, OrderItem, Payment, Refund


class OrderError(Exception):
    pass


def _event(order, status, note=""):
    OrderEvent.objects.create(order=order, status=status, note=note)


def _reserve(variant_id, qty):
    n = Inventory.objects.filter(variant_id=variant_id, available_stock__gte=qty).update(
        available_stock=F("available_stock") - qty, reserved_stock=F("reserved_stock") + qty)
    if n != 1:
        raise OrderError("Insufficient stock for one or more items.")


def _release(order):
    for it in order.items.all():
        Inventory.objects.filter(variant_id=it.variant_id, reserved_stock__gte=it.quantity).update(
            available_stock=F("available_stock") + it.quantity, reserved_stock=F("reserved_stock") - it.quantity)


@transaction.atomic
def place_order(user, shipping_addr, billing_addr, coupon_code=""):
    lines = cart_lines(user)
    if not lines: raise OrderError("Cart is empty.")
    discount, coupon = 0, None
    if coupon_code:
        from coupons.models import CouponError
        try: coupon, discount = validate_coupon(coupon_code, user, [(l["variant"], l["qty"], l["price"]) for l in lines])
        except CouponError as e: raise OrderError(str(e))
    t = compute_totals(lines, discount)
    order = Order.objects.create(user=user, shipping_address=shipping_addr.as_text(), billing_address=billing_addr.as_text(),
        mrp_total=t["mrp"], subtotal=t["subtotal"], discount=t["coupon_discount"], tax=t["tax"],
        shipping_fee=t["shipping"], total=t["total"], coupon_code=coupon.code if coupon else "")
    for l in sorted(lines, key=lambda x: x["variant"].id):   # stable lock order avoids deadlocks
        v = l["variant"]
        if not v.is_active or not v.product.is_active: raise OrderError(f"{v.product.name} is unavailable.")
        _reserve(v.id, l["qty"])
        OrderItem.objects.create(order=order, variant=v, product_name=v.product.name, sku=v.sku, quantity=l["qty"], unit_price=l["price"])
    if coupon: CouponUsage.objects.create(coupon=coupon, user=user, order=order)
    Payment.objects.create(order=order, user=user, amount=order.total, transaction_ref="TXN" + order.number)
    _event(order, "PLACED", "Order placed, awaiting payment")
    return order


@transaction.atomic
def confirm_payment(order, success=True):
    order = Order.objects.select_for_update().get(pk=order.pk)
    pay = order.payments.filter(status="PENDING").first()
    if order.status != "PLACED" or not pay: raise OrderError("Order is not awaiting payment.")
    if success:
        pay.status, pay.paid_at = "SUCCESS", timezone.now(); pay.save()
        for it in order.items.all():
            n = Inventory.objects.filter(variant_id=it.variant_id, reserved_stock__gte=it.quantity).update(
                reserved_stock=F("reserved_stock") - it.quantity, sold_stock=F("sold_stock") + it.quantity)
            if n != 1: raise OrderError("Stock reservation lost.")
        order.status, order.payment_status = "CONFIRMED", "SUCCESS"; order.save()
        from cart.models import CartItem
        CartItem.objects.filter(cart__user=order.user, saved_for_later=False, variant__in=[i.variant for i in order.items.all()]).delete()
        _event(order, "CONFIRMED", "Payment received"); notify(order.user, f"Order {order.number} confirmed.")
    else:
        pay.status = "FAILED"; pay.save(); _release(order)
        order.status, order.payment_status = "CANCELLED", "FAILED"; order.save()
        _release_coupon(order); _event(order, "CANCELLED", "Payment failed")
    return order


def _release_coupon(order):
    CouponUsage.objects.filter(order=order).delete()


@transaction.atomic
def cancel_order(order):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status == "PLACED":
        _release(order); order.payments.filter(status="PENDING").update(status="CANCELLED"); order.payment_status = "CANCELLED"
    elif order.status in ("CONFIRMED", "PACKED"):
        for it in order.items.all():
            Inventory.objects.filter(variant_id=it.variant_id).update(sold_stock=F("sold_stock") - it.quantity, available_stock=F("available_stock") + it.quantity)
        order.payments.filter(status="SUCCESS").update(status="REFUNDED"); order.payment_status = "REFUNDED"
    else:
        raise OrderError("Order can no longer be cancelled.")
    order.status = "CANCELLED"; order.save(); _release_coupon(order)
    _event(order, "CANCELLED", "Cancelled"); notify(order.user, f"Order {order.number} cancelled.")
    return order


FLOW = {"CONFIRMED": "PACKED", "PACKED": "SHIPPED", "SHIPPED": "OUT_FOR_DELIVERY", "OUT_FOR_DELIVERY": "DELIVERED"}


@transaction.atomic
def advance_order(order, to=None, note=""):
    order = Order.objects.select_for_update().get(pk=order.pk)
    nxt = FLOW.get(order.status)
    if not nxt or (to and to != nxt): raise OrderError(f"Cannot move from {order.status} to {to or '?'}.")
    order.status = nxt; order.save(); _event(order, nxt, note)
    notify(order.user, f"Order {order.number}: {nxt.replace('_', ' ').title()}")
    return order


@transaction.atomic
def request_return(order, reason, details="", evidence=None):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status != "DELIVERED": raise OrderError("Only delivered orders can be returned.")
    from .models import ReturnRequest
    r = ReturnRequest.objects.create(order=order, reason=reason, details=details, evidence=evidence)
    order.status = "RETURN_REQUESTED"; order.save(); _event(order, "RETURN_REQUESTED", reason)
    return r


@transaction.atomic
def update_return(rr, status):
    from .models import ReturnRequest
    rr = ReturnRequest.objects.select_for_update().get(pk=rr.pk); order = rr.order
    allowed = {"REQUESTED": {"APPROVED", "REJECTED"}, "APPROVED": {"RECEIVED"}, "RECEIVED": {"REFUND_APPROVED"},
               "REFUND_APPROVED": {"REFUNDED"}}
    if status not in allowed.get(rr.status, set()): raise OrderError(f"Cannot move return from {rr.status} to {status}.")
    rr.status = status; rr.save()
    if status == "REJECTED":
        order.status = "DELIVERED"; order.save(); _event(order, "DELIVERED", "Return rejected")
    elif status == "RECEIVED":
        for it in order.items.all():       # stock consistency on return
            Inventory.objects.filter(variant_id=it.variant_id).update(
                returned_stock=F("returned_stock") + it.quantity, sold_stock=F("sold_stock") - it.quantity,
                available_stock=F("available_stock") + it.quantity)
        order.status = "RETURNED"; order.save(); _event(order, "RETURNED", "Items received")
    elif status == "REFUNDED":
        Refund.objects.create(return_request=rr, amount=order.total)
        order.payments.filter(status="SUCCESS").update(status="REFUNDED")
        order.status, order.payment_status = "REFUNDED", "REFUNDED"; order.save(); _event(order, "REFUNDED", "Refund issued")
        notify(order.user, f"Refund for {order.number} issued.")
    return rr
