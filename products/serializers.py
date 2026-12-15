from rest_framework import serializers
from .models import *
from .validators import validate_image


class CategorySerializer(serializers.ModelSerializer):
    subcategories = serializers.SerializerMethodField()
    class Meta:
        model = Category; fields = ["id", "name", "slug", "subcategories"]
    def get_subcategories(self, c): return [{"id": s.id, "name": s.name} for s in c.subcategories.all()]


class VariantSerializer(serializers.ModelSerializer):
    final_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    stock = serializers.SerializerMethodField()
    class Meta:
        model = ProductVariant; fields = ["id", "sku", "size", "color", "price", "final_price", "is_active", "stock"]
    def get_stock(self, v):
        inv = getattr(v, "inventory", None); return inv.available_stock if inv else 0


class ImageSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(required=False, allow_null=True, validators=[validate_image])
    url = serializers.SerializerMethodField()
    class Meta:
        model = ProductImage; fields = ["id", "image", "image_url", "url", "credit", "is_primary"]
    def get_url(self, o):
        if o.image_url: return o.image_url
        if not o.image: return ""
        req = self.context.get("request"); return req.build_absolute_uri(o.image.url) if req else o.image.url
    def validate(self, d):
        if not d.get("image") and not d.get("image_url"):
            raise serializers.ValidationError("Provide an image file or an image_url.")
        return d


class ProductSerializer(serializers.ModelSerializer):
    variants = VariantSerializer(many=True, required=False)
    images = ImageSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    brand_name = serializers.CharField(source="brand.name", read_only=True, default=None)
    rating = serializers.SerializerMethodField()
    min_price = serializers.SerializerMethodField()
    in_stock = serializers.SerializerMethodField()
    class Meta:
        model = Product
        fields = ["id", "name", "slug", "description", "category", "category_name", "subcategory", "brand",
                  "brand_name", "discount_percent", "is_featured", "is_active", "variants", "images",
                  "rating", "min_price", "in_stock", "view_count"]
        read_only_fields = ["slug", "view_count"]
    def get_rating(self, p): return p.rating_stats()
    def get_min_price(self, p):
        vs = [v.final_price for v in p.variants.all() if v.is_active]; return str(min(vs)) if vs else None
    def get_in_stock(self, p):
        return any(getattr(v, "inventory", None) and v.inventory.available_stock > 0 for v in p.variants.all())
    def create(self, data):
        variants = data.pop("variants", [])
        p = Product.objects.create(**data)
        for v in variants: self._mk_variant(p, v)
        return p
    def update(self, inst, data):
        data.pop("variants", None)
        return super().update(inst, data)
    def _mk_variant(self, p, v):
        stock = int(self.initial_data_stock(v))
        pv = ProductVariant.objects.create(product=p, **{k: v[k] for k in ("sku", "size", "color", "price") if k in v})
        Inventory.objects.create(variant=pv, opening_stock=stock, available_stock=stock)
    def initial_data_stock(self, v):
        for raw in self.initial_data.get("variants", []):
            if raw.get("sku") == v.get("sku"): return raw.get("stock", 0)
        return 0


class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.username", read_only=True)
    helpful_votes = serializers.SerializerMethodField()
    not_helpful_votes = serializers.SerializerMethodField()
    class Meta:
        model = Review
        fields = ["id", "product", "user", "rating", "title", "description", "verified_purchase",
                  "created_at", "helpful_votes", "not_helpful_votes"]
        read_only_fields = ["verified_purchase", "user", "created_at"]
    def get_helpful_votes(self, r): return r.votes.filter(helpful=True).count()
    def get_not_helpful_votes(self, r): return r.votes.filter(helpful=False).count()
