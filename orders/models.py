import uuid
from django.conf import settings
from django.db import models


class Order(models.Model):
    STATUSES = ["PLACED", "CONFIRMED", "PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED",
                "RETURN_REQUESTED", "RETURNED", "REFUNDED"]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    number = models.CharField(max_length=20, unique=True, editable=False)
    status = models.CharField(max_length=20, choices=[(s, s) for s in STATUSES], default="PLACED", db_index=True)
    payment_status = models.CharField(max_length=10, default="PENDING", db_index=True)
    shipping_address = models.TextField(); billing_address = models.TextField()
    mrp_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=12, decimal_places=2)
    shipping_fee = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    coupon_code = models.CharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta: ordering = ["-created_at"]
    def save(self, *a, **k):
        if not self.number: self.number = "ORD" + uuid.uuid4().hex[:10].upper()
        super().save(*a, **k)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey("products.ProductVariant", on_delete=models.PROTECT)
    product_name = models.CharField(max_length=200)
    sku = models.CharField(max_length=60)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)   # snapshot of server price
    @property
    def line_total(self): return self.unit_price * self.quantity


class Payment(models.Model):
    STATUS = ["PENDING", "SUCCESS", "FAILED", "REFUNDED", "CANCELLED"]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, default="PENDING")
    transaction_ref = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)


class OrderEvent(models.Model):  # tracking timeline
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=20)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["created_at"]


class Shipment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="shipment")
    carrier = models.CharField(max_length=60, blank=True); tracking_number = models.CharField(max_length=60, blank=True)


class ReturnRequest(models.Model):
    STATUS = ["REQUESTED", "APPROVED", "REJECTED", "RECEIVED", "REFUND_APPROVED", "REFUNDED"]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="returns")
    reason = models.CharField(max_length=200); details = models.TextField(blank=True)
    evidence = models.ImageField(upload_to="returns/", blank=True, null=True)
    status = models.CharField(max_length=20, default="REQUESTED")
    created_at = models.DateTimeField(auto_now_add=True)


class Refund(models.Model):
    return_request = models.OneToOneField(ReturnRequest, on_delete=models.CASCADE, related_name="refund")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
