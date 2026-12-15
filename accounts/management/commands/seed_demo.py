import json
import os
import re
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand
from coupons.models import Coupon
from products.models import *
from products.placeholder_art import make_image

CLOTH = ["S", "M", "L", "XL"]; NUM = ["7", "8", "9", "10"]; ONE = [""]
# (category, name, brand, art, price, discount%, sizes, colors)
CATALOG = [
 ("Clothing", "Classic Cotton Tee", "Urbanwear", "tshirt", 599, 10, CLOTH, ["Black", "White", "Navy"]),
 ("Clothing", "Graphic Print Tee", "Urbanwear", "tshirt", 699, 15, CLOTH, ["Red", "Green"]),
 ("Clothing", "Slim Fit Jeans", "DenimCo", "jeans", 1799, 20, ["30", "32", "34"], ["Blue", "Black"]),
 ("Clothing", "Relaxed Chinos", "DenimCo", "jeans", 1499, 10, ["30", "32", "34"], ["Beige", "Navy"]),
 ("Clothing", "Fleece Hoodie", "NorthLoop", "hoodie", 1999, 25, CLOTH, ["Grey", "Black", "Purple"]),
 ("Clothing", "Zip-Up Hoodie", "NorthLoop", "hoodie", 2299, 12, CLOTH, ["Navy", "Green"]),
 ("Footwear", "Runner Pro", "StrideX", "shoe", 3499, 15, NUM, ["Red", "Grey"]),
 ("Footwear", "Street Sneakers", "StrideX", "shoe", 2799, 20, NUM, ["White", "Black"]),
 ("Footwear", "Trail Hiker", "PeakTread", "shoe", 4299, 10, NUM, ["Brown", "Green"]),
 ("Footwear", "Casual Canvas Shoes", "PeakTread", "shoe", 1599, 30, NUM, ["Blue", "Pink"]),
 ("Electronics", "Wireless Earbuds", "SoundOne", "earbuds", 2499, 25, ONE, ["Black", "White"]),
 ("Electronics", "Over-Ear Headphones", "SoundOne", "headphones", 3999, 18, ONE, ["Black", "Silver"]),
 ("Electronics", "Smart Watch", "TickTock", "watch", 4999, 5, ONE, ["Silver", "Black"]),
 ("Electronics", "Fitness Band", "TickTock", "watch", 1999, 22, ONE, ["Black", "Pink"]),
 ("Electronics", "Bluetooth Speaker", "SoundOne", "speaker", 2199, 15, ONE, ["Blue", "Red"]),
 ("Electronics", "Portable Mini Speaker", "Boomly", "speaker", 1299, 10, ONE, ["Green", "Black"]),
 ("Home & Kitchen", "Insulated Steel Bottle", "HydroPure", "bottle", 799, 10, ONE, ["Silver", "Blue", "Black"]),
 ("Home & Kitchen", "Ceramic Coffee Mug", "CasaBrew", "mug", 349, 0, ONE, ["White", "Red"]),
 ("Home & Kitchen", "Travel Mug", "CasaBrew", "mug", 649, 12, ONE, ["Black", "Green"]),
 ("Home & Kitchen", "Study Desk Lamp", "Lumio", "lamp", 1199, 20, ONE, ["White", "Black"]),
 ("Home & Kitchen", "Bedside Lamp", "Lumio", "lamp", 899, 15, ONE, ["Yellow", "Beige"]),
 ("Home & Kitchen", "Glass Water Bottle", "HydroPure", "bottle", 549, 8, ONE, ["Blue", "Pink"]),
 ("Accessories", "Everyday Backpack", "PackIt", "backpack", 1799, 20, ONE, ["Black", "Navy", "Grey"]),
 ("Accessories", "Laptop Backpack", "PackIt", "backpack", 2599, 15, ONE, ["Black", "Brown"]),
 ("Accessories", "Polarized Sunglasses", "Shadeline", "sunglasses", 1299, 25, ONE, ["Black", "Brown"]),
 ("Accessories", "Aviator Sunglasses", "Shadeline", "sunglasses", 1599, 10, ONE, ["Silver", "Yellow"]),
 ("Accessories", "Baseball Cap", "Urbanwear", "cap", 449, 10, ONE, ["Black", "Red", "Navy"]),
 ("Accessories", "Bucket Hat", "Urbanwear", "cap", 549, 20, ONE, ["Beige", "Green"]),
 ("Sports", "Training Football", "GameDay", "ball", 899, 12, ["5"], ["Orange", "White"]),
 ("Sports", "Basketball", "GameDay", "ball", 1099, 10, ["7"], ["Orange", "Brown"]),
 ("Sports", "Yoga Water Bottle", "FlexFit", "bottle", 699, 15, ONE, ["Purple", "Green"]),
 ("Sports", "Gym Backpack", "FlexFit", "backpack", 1399, 18, ONE, ["Black", "Red"]),
 ("Sports", "Running Cap", "FlexFit", "cap", 499, 5, ONE, ["Yellow", "Black"]),
 ("Sports", "Sport Sunglasses", "Shadeline", "sunglasses", 999, 20, ONE, ["Black", "Orange"]),
 ("Sports", "Cricket Tee", "GameDay", "tshirt", 799, 10, CLOTH, ["Blue", "White"]),
 ("Sports", "Track Pants", "FlexFit", "jeans", 1299, 15, CLOTH, ["Black", "Grey"]),
]


class Command(BaseCommand):
    help = "Load demo catalogue (real photos from seed_images/ if present, else generated art), coupons and demo users"

    @staticmethod
    def remote_photos(p):
        """Verified Unsplash photos listed in seed_image_urls.json (served from Unsplash's CDN, nothing stored locally)."""
        f = Path(settings.BASE_DIR) / "seed_image_urls.json"
        if not f.exists(): return []
        return [e for e in json.loads(f.read_text()).get(p.slug, []) if isinstance(e, dict) and e.get("photo")]

    @staticmethod
    def real_photos(p):
        """seed_images/<product-slug>.jpg  (extra photos: <slug>-2.jpg, <slug>-3.jpg ...)"""
        d = Path(settings.BASE_DIR) / "seed_images"
        if not d.is_dir(): return []
        pat = re.compile(rf"^{re.escape(p.slug)}(-\d+)?\.(jpe?g|png|webp)$", re.I)
        return sorted(f for f in d.iterdir() if pat.match(f.name))

    def handle(self, *a, **k):
        call_command("setup_roles"); U = get_user_model()
        ADMIN_PW = os.environ.get("SEED_ADMIN_PASSWORD", "Admin@12345"); STAFF_PW = os.environ.get("SEED_STAFF_PASSWORD", "Staff@12345"); CUST_PW = os.environ.get("SEED_CUSTOMER_PASSWORD", "Customer@12345")
        if not U.objects.filter(username="admin").exists():
            U.objects.create_superuser("admin", "admin@shop.local", ADMIN_PW, email_verified=True)
        for name, role in [("pm", "PRODUCT MANAGER"), ("om", "ORDER MANAGER"), ("im", "INVENTORY MANAGER"), ("support", "CUSTOMER SUPPORT")]:
            if not U.objects.filter(username=name).exists():
                u = U.objects.create_user(name, f"{name}@shop.local", STAFF_PW, is_staff=True); u.groups.add(Group.objects.get(name=role))
        if not U.objects.filter(username="customer").exists():
            U.objects.create_user("customer", "customer@shop.local", CUST_PW)

        seen_cat = set()
        for cat, name, brand, art, price, disc, sizes, colors in CATALOG:
            c, _ = Category.objects.get_or_create(name=cat); b, _ = Brand.objects.get_or_create(name=brand)
            p = Product.objects.filter(name=name).first()
            if not p:
                p = Product.objects.create(name=name, category=c, brand=b, discount_percent=disc, is_featured=cat not in seen_cat,
                                           description=f"{name} by {brand}. Quality {cat.lower()} essentials at a fair price.")
                seen_cat.add(cat)
                for s in sizes:
                    for col in colors:
                        sku = f"{name[:3].upper()}{p.id}-{s}-{col[:3].upper()}".replace(" ", "")
                        v = ProductVariant.objects.create(product=p, sku=sku, size=s, color=col, price=Decimal(price))
                        Inventory.objects.create(variant=v, opening_stock=30, available_stock=30)
            real = self.real_photos(p)
            if real:   # real photos you put in seed_images/ win over generated art
                p.images.all().delete()
                for i, path in enumerate(real):
                    img = ProductImage(product=p, is_primary=(i == 0))
                    img.image.save(f"{p.slug}-{i + 1}{path.suffix.lower()}", ContentFile(path.read_bytes()), save=True)
            elif self.remote_photos(p):   # remote real photos (no local storage)
                p.images.filter(image_url="").delete()   # drop generated illustrations; keep earlier remote rows
                p.images.filter(image_url__startswith="https://images.unsplash.com/").delete()
                for i, e in enumerate(self.remote_photos(p)):
                    ProductImage.objects.create(product=p, is_primary=(i == 0), credit=e.get("credit", ""),
                        image_url=f"https://images.unsplash.com/{e['photo']}?auto=format&fit=crop&w=900&q=80")
            elif not p.images.exists():   # fallback: generated illustration
                for i, col in enumerate(colors[:2]):
                    img = ProductImage(product=p, is_primary=(i == 0))
                    img.image.save(f"{p.slug}-{col.lower()}.webp", ContentFile(make_image(art, col, cat, name)), save=True)

        for code, t, val, mn in [("WELCOME10", "PERCENT", 10, 0), ("SALE20", "PERCENT", 20, 1000), ("FESTIVE500", "FIXED", 500, 3000), ("NEWUSER", "PERCENT", 15, 0)]:
            Coupon.objects.get_or_create(code=code, defaults={"discount_type": t, "value": val, "min_order_value": mn,
                                         "max_discount": Decimal(1000) if t == "PERCENT" else None, "new_users_only": code == "NEWUSER"})
        self.stdout.write(f"Demo data ready: {Product.objects.count()} products.")
