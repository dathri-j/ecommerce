from decimal import Decimal
import os
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand
from coupons.models import Coupon
from products.models import *

class Command(BaseCommand):
    help = "Load demo catalogue, coupons and demo users"
    def handle(self, *a, **k):
        call_command("setup_roles"); U = get_user_model()
        ADMIN_PW = os.environ.get("SEED_ADMIN_PASSWORD", "Admin@12345"); STAFF_PW = os.environ.get("SEED_STAFF_PASSWORD", "Staff@12345"); CUST_PW = os.environ.get("SEED_CUSTOMER_PASSWORD", "Customer@12345")
        if not U.objects.filter(username="admin").exists():
            U.objects.create_superuser("admin", "admin@shop.local", ADMIN_PW, email_verified=True)
        for name, role in [("pm", "PRODUCT MANAGER"), ("om", "ORDER MANAGER"), ("im", "INVENTORY MANAGER"), ("support", "CUSTOMER SUPPORT")]:
            if not U.objects.filter(username=name).exists():
                u = U.objects.create_user(name, f"{name}@shop.local", STAFF_PW, is_staff=True); u.groups.add(Group.objects.get(name=role))
        if not U.objects.filter(username="customer").exists():
            U.objects.create_user("customer", "customer@shop.local", "Customer@12345")
        data = {"Clothing": [("Classic Tee", "Urbanwear", 599, 10, ["S", "M", "L"], ["Black", "White"]),
                             ("Slim Jeans", "DenimCo", 1799, 20, ["30", "32", "34"], ["Blue"])],
                "Footwear": [("Runner Pro", "StrideX", 3499, 15, ["8", "9", "10"], ["Red", "Grey"])],
                "Electronics": [("Wireless Earbuds", "SoundOne", 2499, 25, [""], ["Black"]),
                                ("Smart Watch", "TickTock", 4999, 5, [""], ["Silver", "Black"])]}
        for cat, items in data.items():
            c, _ = Category.objects.get_or_create(name=cat)
            for name, brand, price, disc, sizes, colors in items:
                if Product.objects.filter(name=name).exists(): continue
                b, _ = Brand.objects.get_or_create(name=brand)
                p = Product.objects.create(name=name, category=c, brand=b, discount_percent=disc, is_featured=True, description=f"{name} by {brand}.")
                for s in sizes:
                    for col in colors:
                        v = ProductVariant.objects.create(product=p, sku=f"{name[:3].upper()}-{s}-{col[:3].upper()}".replace(" ", ""), size=s, color=col, price=Decimal(price))
                        Inventory.objects.create(variant=v, opening_stock=30, available_stock=30)
        for code, t, val, mn in [("WELCOME10", "PERCENT", 10, 0), ("SALE20", "PERCENT", 20, 1000), ("FESTIVE500", "FIXED", 500, 3000), ("NEWUSER", "PERCENT", 15, 0)]:
            Coupon.objects.get_or_create(code=code, defaults={"discount_type": t, "value": val, "min_order_value": mn,
                                         "max_discount": Decimal(1000) if t == "PERCENT" else None, "new_users_only": code == "NEWUSER"})
        self.stdout.write("Demo data ready (passwords come from SEED_*_PASSWORD env vars, defaults in README)")
