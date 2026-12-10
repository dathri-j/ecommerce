"""Search + filter + sort helper for product listing (no extra dependency)."""
from django.db.models import Avg, Exists, OuterRef, Q
from products.models import Inventory


def apply_product_filters(qs, p):
    if q := p.get("search"):
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(brand__name__icontains=q))
    if c := p.get("category"):
        qs = qs.filter(Q(category__slug=c) | Q(category__name__iexact=c) | Q(category_id=c if c.isdigit() else -1))
    if s := p.get("subcategory"): qs = qs.filter(subcategory_id=s)
    if b := p.get("brand"): qs = qs.filter(Q(brand__name__iexact=b) | Q(brand_id=b if b.isdigit() else -1))
    if p.get("size"): qs = qs.filter(variants__size__iexact=p["size"])
    if p.get("color"): qs = qs.filter(variants__color__iexact=p["color"])
    try:
        if p.get("min_price"): qs = qs.filter(variants__price__gte=p["min_price"])
        if p.get("max_price"): qs = qs.filter(variants__price__lte=p["max_price"])
        if p.get("min_rating"):
            qs = qs.annotate(avg_r=Avg("reviews__rating", filter=Q(reviews__is_approved=True))).filter(avg_r__gte=p["min_rating"])
    except Exception:
        pass
    if p.get("in_stock") in ("1", "true", "True"):
        qs = qs.filter(variants__inventory__available_stock__gt=0)
    if p.get("featured"): qs = qs.filter(is_featured=True)
    qs = qs.distinct()
    sort = {"price_asc": "variants__price", "price_desc": "-variants__price", "newest": "-created_at",
            "name": "name", "popular": "-view_count"}.get(p.get("sort"))
    if sort:
        from django.db.models import Min
        if "price" in sort:
            qs = qs.annotate(_p=Min("variants__price")).order_by("_p" if sort == "variants__price" else "-_p")
        else:
            qs = qs.order_by(sort)
    return qs
