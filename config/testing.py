"""Shared fixtures for the test-suite (cart, orders, coupons, security, catalogue, analytics)."""
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from accounts.models import Address
from cart.services import compute_totals
from coupons.models import Coupon
from products.models import *

U = get_user_model()
PW = "Str0ng!Passw0rd"




class Base(APITestCase):
    def setUp(self):
        call_command("setup_roles")
        self.cat = Category.objects.create(name="Tees")
        self.p = Product.objects.create(name="Tee", category=self.cat, discount_percent=10)
        self.v = ProductVariant.objects.create(product=self.p, sku="T1", size="M", color="Red", price=Decimal("1000"))
        self.inv = Inventory.objects.create(variant=self.v, opening_stock=5, available_stock=5)
        self.alice = U.objects.create_user("alice", "a@x.com", PW)
        self.bob = U.objects.create_user("bob", "b@x.com", PW)
        for u in (self.alice, self.bob):
            Address.objects.create(user=u, full_name=u.username, phone="1", line1="x", city="c", state="s", postal_code="1", is_default=True)

    def login(self, u):
        r = self.client.post("/api/auth/login/", {"username": u.username, "password": PW}); self.assertEqual(r.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + r.data["access"])

    def staff(self, role):
        s = U.objects.create_user("s_" + role[:3], "s@x.com", PW, is_staff=True); s.groups.add(Group.objects.get(name=role)); return s

    def add(self, qty=1):
        return self.client.post("/api/cart/add/", {"variant_id": self.v.id, "quantity": qty}, format="json")

    def order(self, user, coupon=""):
        self.login(user); a = user.addresses.first()
        return self.client.post("/api/orders/", {"shipping_address_id": a.id, "coupon_code": coupon}, format="json")

    def pay(self, oid, outcome="success"):
        pid = self.client.post("/api/payment/create/", {"order_id": oid}, format="json").data["payment_id"]
        return self.client.post("/api/payment/verify/", {"payment_id": pid, "outcome": outcome}, format="json")

    def inv_refresh(self): self.inv.refresh_from_db(); return self.inv


