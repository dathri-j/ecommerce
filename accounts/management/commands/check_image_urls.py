import urllib.request
from concurrent.futures import ThreadPoolExecutor
from django.core.management.base import BaseCommand
from products.models import ProductImage


def probe(url, timeout=12):
    """Return (ok, detail). Uses HEAD, falls back to a ranged GET; requires a 200 and an image/* content type."""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": "ShopPy-image-check/1.0", "Range": "bytes=0-1023"} if method == "GET" else {"User-Agent": "ShopPy-image-check/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                ctype = r.headers.get("Content-Type", "")
                if r.status in (200, 206) and ctype.startswith("image/"): return True, f"{r.status} {ctype}"
                return False, f"{r.status} {ctype or 'no content-type'}"
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            if method == "HEAD": continue
    return False, last


class Command(BaseCommand):
    help = "Check that every remote product image URL loads (200 + image content-type). Use --remove-broken to delete failures."

    def add_arguments(self, parser):
        parser.add_argument("--remove-broken", action="store_true", help="delete image rows whose URL fails")

    def handle(self, *a, **o):
        rows = list(ProductImage.objects.exclude(image_url="").select_related("product"))
        if not rows: self.stdout.write("No remote image URLs in the database."); return
        with ThreadPoolExecutor(8) as ex: results = list(ex.map(lambda r: probe(r.image_url), rows))
        bad = 0
        for r, (ok, detail) in zip(rows, results):
            self.stdout.write(f"{'OK  ' if ok else 'FAIL'} {r.product.name:<28} {detail}  {'' if ok else r.image_url}")
            if not ok:
                bad += 1
                if o["remove_broken"]: r.delete()
        self.stdout.write(f"\n{len(rows) - bad}/{len(rows)} image URLs load" + (f"; {bad} removed" if bad and o["remove_broken"] else ""))
        if bad and not o["remove_broken"]: raise SystemExit(1)
