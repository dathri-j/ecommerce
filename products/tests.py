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


class RemoteImageTests(Base):
    def test_remote_url_is_served_and_fallback_fields_present(self):
        ProductImage.objects.create(product=self.p, image_url="https://images.unsplash.com/photo-1?w=900", credit="X / Unsplash", is_primary=True)
        d = self.client.get(f"/api/products/{self.p.id}/").data
        self.assertEqual(d["images"][0]["url"], "https://images.unsplash.com/photo-1?w=900")
        self.assertEqual(d["images"][0]["credit"], "X / Unsplash")

    def test_image_needs_file_or_url(self):
        self.login(self.staff("PRODUCT MANAGER"))
        r = self.client.post(f"/api/products/{self.p.id}/images/", {}, format="multipart"); self.assertEqual(r.status_code, 400)

    def test_url_checker_reports_ok_and_fail(self):
        from io import StringIO
        from unittest import mock
        from django.core.management import call_command
        ProductImage.objects.create(product=self.p, image_url="https://good.example/a.jpg")
        ProductImage.objects.create(product=self.p, image_url="https://bad.example/b.jpg")
        class R:
            def __init__(s, st, ct): s.status, s.headers = st, {"Content-Type": ct}
            def __enter__(s): return s
            def __exit__(s, *a): return False
        def fake(req, timeout=0):
            if "good.example" in req.full_url: return R(200, "image/jpeg")
            return R(404, "text/html")
        out = StringIO()
        with mock.patch("urllib.request.urlopen", fake):
            with self.assertRaises(SystemExit): call_command("check_image_urls", stdout=out)
            call_command("check_image_urls", "--remove-broken", stdout=out)
        self.assertIn("1/2 image URLs load", out.getvalue())
        self.assertEqual(ProductImage.objects.exclude(image_url="").count(), 1)
