from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class Coupon(models.Model):
    PCT, FIXED = "PERCENT", "FIXED"
    code = models.CharField(max_length=30, unique=True)
    discount_type = models.CharField(max_length=10, choices=[(PCT, "Percent"), (FIXED, "Fixed")])
    value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_value = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_discount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True)       # total uses
    per_user_limit = models.PositiveIntegerField(default=1)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)  # user-specific
    categories = models.ManyToManyField("products.Category", blank=True)
    products = models.ManyToManyField("products.Product", blank=True)
    new_users_only = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    def save(self, *a, **k):
        self.code = self.code.upper().strip(); super().save(*a, **k)

    def __str__(self): return self.code


class CouponUsage(models.Model):
    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name="usages")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    order = models.OneToOneField("orders.Order", on_delete=models.CASCADE, related_name="coupon_usage")
    created_at = models.DateTimeField(auto_now_add=True)


class CouponError(Exception):
    pass


def validate_coupon(code, user, lines):
    """lines: list of (variant, qty, unit_price). Returns (coupon, discount Decimal). Raises CouponError."""
    code = (code or "").upper().strip()
    try:
        c = Coupon.objects.get(code=code, is_active=True)
    except Coupon.DoesNotExist:
        raise CouponError("Invalid coupon.")
    now = timezone.now()
    if c.expires_at and c.expires_at < now:
        raise CouponError("Coupon expired.")
    if c.user_id and c.user_id != user.id:
        raise CouponError("Coupon not valid for this account.")
    if c.usage_limit is not None and c.usages.count() >= c.usage_limit:
        raise CouponError("Coupon usage limit reached.")
    if c.usages.filter(user=user).count() >= c.per_user_limit:
        raise CouponError("You have already used this coupon.")
    if c.new_users_only and user.orders.exclude(status="CANCELLED").exists():
        raise CouponError("Coupon is for new customers only.")
    cats = set(c.categories.values_list("id", flat=True)); prods = set(c.products.values_list("id", flat=True))
    eligible = Decimal("0")
    for v, qty, price in lines:
        if (not cats and not prods) or v.product.category_id in cats or v.product_id in prods:
            eligible += price * qty
    subtotal = sum((p * q for _, q, p in lines), Decimal("0"))
    if subtotal < c.min_order_value:
        raise CouponError(f"Minimum order value is {c.min_order_value}.")
    if eligible <= 0:
        raise CouponError("Coupon does not apply to items in your cart.")
    d = eligible * c.value / 100 if c.discount_type == Coupon.PCT else c.value
    if c.max_discount is not None:
        d = min(d, c.max_discount)
    d = min(d, eligible).quantize(Decimal("0.01"))
    return c, d
