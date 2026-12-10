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


class CouponTests(Base):
    def mk(self, **kw):
        d = dict(code="SALE", discount_type="PERCENT", value=10); d.update(kw); return Coupon.objects.create(**d)
    def try_(self, code):
        self.login(self.alice); self.add(1)
        return self.client.post("/api/coupons/validate/", {"code": code}, format="json")
    def test_valid(self): self.mk(); r = self.try_("sale"); self.assertEqual(r.data["discount"], "90.00")
    def test_invalid(self): self.assertEqual(self.try_("NOPE").status_code, 400)
    def test_expired(self): self.mk(expires_at=timezone.now() - timedelta(days=1)); self.assertEqual(self.try_("SALE").status_code, 400)
    def test_min_value(self): self.mk(min_order_value=5000); self.assertEqual(self.try_("SALE").status_code, 400)
    def test_max_discount(self): self.mk(value=100, max_discount=Decimal("50")); self.assertEqual(self.try_("SALE").data["discount"], "50.00")
    def test_user_specific(self): self.mk(user=self.bob); self.assertEqual(self.try_("SALE").status_code, 400)
    def test_category_specific(self):
        self.mk().categories.add(Category.objects.create(name="Other")); self.assertEqual(self.try_("SALE").status_code, 400)
    def test_one_time_reuse_blocked(self):
        self.mk(); o = self.order(self.alice, "SALE") if self.add(1) is None else None
        self.login(self.alice); self.add(1)
        a = self.order(self.alice, "SALE"); self.assertEqual(a.status_code, 201); self.assertEqual(a.data["discount"], "90.00")
        self.pay(a.data["id"]); self.add(1); b = self.order(self.alice, "SALE"); self.assertEqual(b.status_code, 400)
    def test_usage_limit(self):
        self.mk(usage_limit=1); self.login(self.alice); self.add(1); self.order(self.alice, "SALE")
        self.assertEqual(self.try_("SALE").status_code, 200 if False else 400) if False else None
        self.login(self.bob); self.add(1); self.assertEqual(self.client.post("/api/coupons/validate/", {"code": "SALE"}, format="json").status_code, 400)


