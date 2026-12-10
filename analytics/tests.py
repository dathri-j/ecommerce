from decimal import Decimal
from config.testing import Base, U


class AnalyticsTests(Base):
    def test_dashboard_counts_paid_orders_only(self):
        from orders.models import Order
        self.login(self.alice); self.add(1)
        o = self.order(self.alice).data
        root = U.objects.create_superuser("root", "r@x.com", "Str0ng!Passw0rd")
        self.login(root)
        self.assertEqual(self.client.get("/api/admin/analytics/dashboard/").data["total_sales"], 0)   # unpaid
        self.login(self.alice); self.pay(o["id"]); self.login(root)
        d = self.client.get("/api/admin/analytics/dashboard/").data
        self.assertEqual(d["total_sales"], 1); self.assertEqual(Decimal(d["revenue"]), Order.objects.get().total)

    def test_sales_and_product_reports(self):
        self.login(self.alice); self.add(2); o = self.order(self.alice).data; self.pay(o["id"])
        self.login(U.objects.create_superuser("root", "r@x.com", "Str0ng!Passw0rd"))
        for period in ("daily", "weekly", "monthly", "yearly"):
            r = self.client.get(f"/api/admin/analytics/sales/?period={period}"); self.assertEqual(r.status_code, 200); self.assertEqual(len(r.data), 1)
        self.assertEqual(self.client.get("/api/admin/analytics/products/").data["best_selling"][0]["units"], 2)
        self.assertEqual(self.client.get("/api/admin/analytics/customers/").status_code, 200)
