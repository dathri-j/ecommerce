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


class SecurityTests(Base):
    ADMIN_URLS = ["/api/admin/orders/", "/api/admin/customers/", "/api/admin/analytics/dashboard/", "/api/admin/inventory/",
                  "/api/admin/coupons/", "/api/admin/returns/", "/api/admin/reviews/"]
    def test_anonymous_blocked(self):
        for u in self.ADMIN_URLS: self.assertIn(self.client.get(u).status_code, (401, 403), u)
    def test_customer_cannot_access_admin(self):
        self.login(self.alice)
        for u in self.ADMIN_URLS: self.assertEqual(self.client.get(u).status_code, 403, u)
        self.assertEqual(self.client.post("/api/products/", {"name": "x", "category": self.cat.id}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/products/{self.p.id}/").status_code, 403)
    def test_role_separation(self):
        self.login(self.staff("CUSTOMER SUPPORT"))
        self.assertEqual(self.client.get("/api/admin/customers/").status_code, 200)
        self.assertEqual(self.client.get("/api/admin/analytics/dashboard/").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/products/{self.p.id}/").status_code, 403)
    def test_super_admin_dashboard(self):
        s = U.objects.create_superuser("root", "r@x.com", PW); self.login(s)
        self.assertEqual(self.client.get("/api/admin/analytics/dashboard/").status_code, 200)
    def test_invalid_jwt(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not.a.jwt"); self.assertEqual(self.client.get("/api/cart/").status_code, 401)
    def test_no_cross_user_order_access(self):
        self.login(self.alice); self.add(1); o = self.order(self.alice).data; self.login(self.bob)
        self.assertEqual(self.client.get(f"/api/orders/{o['id']}/").status_code, 404)
    def test_sql_injection_is_inert(self):
        r = self.client.get("/api/products/", {"search": "' OR 1=1; DROP TABLE products_product;--"}); self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["count"], 0); self.assertTrue(Product.objects.exists())
    def test_bad_input(self):
        self.login(self.alice)
        self.assertEqual(self.add(-3).status_code, 400)
        self.assertEqual(self.client.post("/api/cart/add/", {"variant_id": "abc", "quantity": "x"}, format="json").status_code, 400)
    def test_weak_password_rejected(self):
        r = self.client.post("/api/auth/register/", {"username": "n", "email": "n@x.com", "password": "123"}, format="json"); self.assertEqual(r.status_code, 400)
    def test_register_login_logout(self):
        r = self.client.post("/api/auth/register/", {"username": "n", "email": "n@x.com", "password": PW}, format="json"); self.assertEqual(r.status_code, 201)
        self.assertNotEqual(U.objects.get(username="n").password, PW)
        l = self.client.post("/api/auth/login/", {"username": "n", "password": PW}).data
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + l["access"])
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": l["refresh"]}, format="json").status_code, 204)
        self.assertEqual(self.client.post("/api/auth/refresh/", {"refresh": l["refresh"]}, format="json").status_code, 401)
    def test_file_upload_validation(self):
        self.login(self.staff("PRODUCT MANAGER"))
        bad = SimpleUploadedFile("x.png", b"<script>alert(1)</script>", content_type="image/png")
        self.assertEqual(self.client.post(f"/api/products/{self.p.id}/images/", {"image": bad}, format="multipart").status_code, 400)
    def test_blocked_user_cannot_login(self):
        self.alice.is_blocked = True; self.alice.save()
        self.assertEqual(self.client.post("/api/auth/login/", {"username": "alice", "password": PW}).status_code, 401)


