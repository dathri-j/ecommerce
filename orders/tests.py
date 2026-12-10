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


class InventoryTests(Base):
    def test_last_item_cannot_be_oversold(self):
        Inventory.objects.filter(pk=self.inv.pk).update(available_stock=1)
        for u in (self.alice, self.bob): self.login(u); self.add(1)
        first = self.order(self.alice); second = self.order(self.bob)
        self.assertEqual(first.status_code, 201); self.assertEqual(second.status_code, 400)
        self.assertEqual(self.inv_refresh().available_stock, 0)
    def test_stock_flow_purchase_cancel_return_refund(self):
        self.login(self.alice); self.add(2); o = self.order(self.alice).data
        i = self.inv_refresh(); self.assertEqual((i.available_stock, i.reserved_stock, i.sold_stock), (3, 2, 0))
        self.pay(o["id"]); i = self.inv_refresh(); self.assertEqual((i.available_stock, i.reserved_stock, i.sold_stock), (3, 0, 2))
        self.client.post(f"/api/orders/{o['id']}/cancel/"); i = self.inv_refresh(); self.assertEqual((i.available_stock, i.sold_stock), (5, 0))
        # second order -> deliver -> return -> refund
        self.add(1); o2 = self.order(self.alice).data; self.pay(o2["id"])
        mgr = self.staff("ORDER MANAGER"); self.login(mgr)
        for st in ("PACKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED"):
            self.assertEqual(self.client.post(f"/api/admin/orders/{o2['id']}/status/", {"status": st}, format="json").status_code, 200)
        self.login(self.alice)
        img = SimpleUploadedFile("e.png", self._png(), content_type="image/png")
        r = self.client.post(f"/api/orders/{o2['id']}/return/", {"reason": "damaged", "evidence": img}, format="multipart"); self.assertEqual(r.status_code, 201)
        self.login(mgr)
        for st in ("APPROVED", "RECEIVED", "REFUND_APPROVED", "REFUNDED"):
            self.assertEqual(self.client.post(f"/api/admin/returns/{r.data['id']}/", {"status": st}, format="json").status_code, 200)
        i = self.inv_refresh(); self.assertEqual((i.available_stock, i.sold_stock, i.returned_stock), (5, 0, 1))
        self.assertEqual(self.client.get(f"/api/admin/orders/?status=REFUNDED").data[0]["payment_status"], "REFUNDED")
    def test_failed_payment_releases_stock(self):
        self.login(self.alice); self.add(2); o = self.order(self.alice).data; self.pay(o["id"], "failure")
        i = self.inv_refresh(); self.assertEqual((i.available_stock, i.reserved_stock), (5, 0))
    @staticmethod
    def _png():
        import io; from PIL import Image
        b = io.BytesIO(); Image.new("RGB", (4, 4)).save(b, "PNG"); return b.getvalue()


