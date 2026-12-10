from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from accounts.models import Address
from cart.services import compute_totals
from coupons.models import Coupon
from products.models import *
from config.testing import Base, PW, U


class CalcTests(Base):
    def test_discounted_price(self): self.assertEqual(self.v.final_price, Decimal("900.00"))
    def test_totals(self):
        t = compute_totals([{"variant": self.v, "qty": 2, "price": self.v.final_price}], Decimal("100"))
        self.assertEqual(t["subtotal"], Decimal("1800.00")); self.assertEqual(t["tax"], Decimal("306.00"))
        self.assertEqual(t["shipping"], Decimal("0")); self.assertEqual(t["total"], Decimal("2006.00"))
    def test_shipping_charged_small(self):
        t = compute_totals([{"variant": self.v, "qty": 1, "price": self.v.final_price}]); self.assertEqual(t["shipping"], Decimal("50.00"))



class CartAndPriceTests(Base):
    def test_price_tampering_ignored(self):
        self.login(self.alice)
        r = self.client.post("/api/cart/add/", {"variant_id": self.v.id, "quantity": 1, "price": 1}, format="json")
        self.assertEqual(r.data["items"][0]["unit_price"], "900.00")
        o = self.order(self.alice); self.assertEqual(o.data["items"][0]["unit_price"], "900.00")
        pid = self.client.post("/api/payment/create/", {"order_id": o.data["id"]}, format="json").data["payment_id"]
        bad = self.client.post("/api/payment/verify/", {"payment_id": pid, "amount": "1.00"}, format="json")
        self.assertEqual(bad.status_code, 400)
    def test_cannot_exceed_stock(self):
        self.login(self.alice); self.assertEqual(self.add(6).status_code, 400)
    def test_wishlist_no_duplicates(self):
        self.login(self.alice)
        self.client.post("/api/wishlist/add/", {"product_id": self.p.id}, format="json")
        r = self.client.post("/api/wishlist/add/", {"product_id": self.p.id}, format="json")
        self.assertFalse(r.data["added"]); self.assertEqual(len(self.client.get("/api/wishlist/").data), 1)
    def test_save_for_later_excluded(self):
        self.login(self.alice); d = self.add(1).data
        r = self.client.patch("/api/cart/update/", {"item_id": d["items"][0]["item_id"], "saved_for_later": True}, format="json")
        self.assertEqual(r.data["totals"]["subtotal"], "0.00"); self.assertEqual(len(r.data["saved_for_later"]), 1)


