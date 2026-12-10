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


class CatalogTests(Base):
    def test_filters_sort_pagination_softdelete(self):
        p2 = Product.objects.create(name="Shoe", category=self.cat); v2 = ProductVariant.objects.create(product=p2, sku="S1", size="9", color="Blue", price=Decimal("3000"))
        Inventory.objects.create(variant=v2, available_stock=0)
        g = lambda **q: self.client.get("/api/products/", q).data
        self.assertEqual(g(search="shoe")["count"], 1); self.assertEqual(g(min_price="2000")["count"], 1)
        self.assertEqual(g(in_stock="1")["count"], 1); self.assertEqual(g(color="red")["count"], 1)
        self.assertEqual(g(sort="price_desc")["results"][0]["name"], "Shoe")
        self.login(self.staff("PRODUCT MANAGER")); self.assertEqual(self.client.delete(f"/api/products/{self.p.id}/").status_code, 204)
        self.assertTrue(Product.objects.filter(pk=self.p.pk, is_active=False).exists())
        self.client.credentials(); self.assertEqual(g()["count"], 1)
    def test_review_requires_delivered_purchase(self):
        self.login(self.alice)
        self.assertEqual(self.client.post("/api/reviews/", {"product": self.p.id, "rating": 5, "title": "ok"}, format="json").status_code, 403)
