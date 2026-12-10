"""Server-side pricing. Prices ALWAYS come from the DB, never from the client."""
from decimal import Decimal
from django.conf import settings
from .models import Cart

D = Decimal
Q = D("0.01")


def cart_lines(user, include_saved=False):
    cart, _ = Cart.objects.get_or_create(user=user)
    qs = cart.items.select_related("variant__product", "variant__inventory")
    if not include_saved:
        qs = qs.filter(saved_for_later=False)
    return [{"item": i, "variant": i.variant, "qty": i.quantity, "price": i.variant.final_price} for i in qs]


def compute_totals(lines, discount=D("0")):
    subtotal = sum((l["price"] * l["qty"] for l in lines), D("0")).quantize(Q)
    mrp = sum((l["variant"].price * l["qty"] for l in lines), D("0")).quantize(Q)
    product_discount = mrp - subtotal
    discount = min(D(discount), subtotal).quantize(Q)
    taxable = subtotal - discount
    tax = (taxable * D(settings.TAX_RATE)).quantize(Q)
    shipping = D("0") if (not lines or taxable >= D(settings.FREE_SHIPPING_ABOVE)) else D(settings.SHIPPING_FLAT)
    total = (taxable + tax + shipping).quantize(Q)
    return {"mrp": mrp, "product_discount": product_discount, "subtotal": subtotal, "coupon_discount": discount,
            "tax": tax, "shipping": shipping, "total": total}
