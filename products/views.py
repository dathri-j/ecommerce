from django.db import transaction
from django.db.models import Avg, F, Q
from django_filters_compat import apply_product_filters
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import AreaPermission, has_area
from .models import *
from .serializers import *

ProductWrite = AreaPermission("products", "inventory")


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve", "reviews"):
            return [permissions.AllowAny()]
        return [ProductWrite()]

    def get_queryset(self):
        qs = (Product.objects.select_related("category", "brand")
              .prefetch_related("variants__inventory", "images", "reviews"))
        u = self.request.user
        if not (u.is_authenticated and u.is_staff and has_area(u, "products")):
            qs = qs.filter(is_active=True)
        if self.action == "list":
            qs = apply_product_filters(qs, self.request.query_params)
        return qs

    def retrieve(self, request, *a, **k):
        obj = self.get_object()
        Product.objects.filter(pk=obj.pk).update(view_count=F("view_count") + 1)
        return Response(self.get_serializer(obj).data)

    def destroy(self, request, *a, **k):  # soft delete
        obj = self.get_object(); obj.is_active = False; obj.save(update_fields=["is_active"])
        return Response(status=204)

    @action(detail=True, methods=["post"], url_path="images")
    def add_image(self, request, pk=None):
        p = self.get_object()
        s = ImageSerializer(data={"image": request.FILES.get("image"), "is_primary": request.data.get("is_primary") == "true"})
        s.is_valid(raise_exception=True); s.save(product=p)
        return Response(s.data, status=201)

    @action(detail=True, methods=["get", "post"], url_path="reviews")
    def reviews(self, request, pk=None):
        p = self.get_object()
        if request.method == "GET":
            return Response({"stats": p.rating_stats(),
                             "results": ReviewSerializer(p.reviews.filter(is_approved=True), many=True).data})
        return ReviewCreate().post(request, p)


class ReviewCreate:
    def post(self, request, product):
        from orders.models import OrderItem
        if not request.user.is_authenticated:
            return Response({"detail": "Login required"}, status=401)
        bought = OrderItem.objects.filter(order__user=request.user, variant__product=product,
                                          order__status="DELIVERED").exists()
        if not bought:
            return Response({"detail": "Only customers with a delivered order can review."}, status=403)
        s = ReviewSerializer(data={**request.data.dict(), "product": product.pk} if hasattr(request.data, "dict") else {**request.data, "product": product.pk})
        s.is_valid(raise_exception=True)
        if Review.objects.filter(product=product, user=request.user).exists():
            return Response({"detail": "Already reviewed"}, status=400)
        r = s.save(user=request.user, verified_purchase=True)
        for f in request.FILES.getlist("images")[:4]:
            validate_image(f); ReviewImage.objects.create(review=r, image=f)
        return Response(ReviewSerializer(r).data, status=201)


class ReviewCreateAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        p = generics_get(Product, request.data.get("product"))
        return ReviewCreate().post(request, p)

def generics_get(model, pk):
    from rest_framework.generics import get_object_or_404
    return get_object_or_404(model, pk=pk, is_active=True)


class ReviewVoteView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, pk):
        r = generics_get_review(pk)
        ReviewVote.objects.update_or_create(review=r, user=request.user, defaults={"helpful": bool(request.data.get("helpful", True))})
        return Response(ReviewSerializer(r).data)

def generics_get_review(pk):
    from rest_framework.generics import get_object_or_404
    return get_object_or_404(Review, pk=pk, is_approved=True)


class ReviewModerationView(APIView):
    permission_classes = [AreaPermission("products")]
    def get(self, request):
        return Response(ReviewSerializer(Review.objects.filter(is_approved=False), many=True).data)
    def post(self, request, pk):
        r = generics_get_review_any(pk); r.is_approved = bool(request.data.get("approve", True)); r.save()
        if not r.is_approved: r.delete()
        return Response({"ok": True})

def generics_get_review_any(pk):
    from rest_framework.generics import get_object_or_404
    return get_object_or_404(Review, pk=pk)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.prefetch_related("subcategories")
    def list(self, request, *a, **k):
        from django.core.cache import cache
        data = cache.get("categories:v1")
        if data is None:
            data = self.get_serializer(self.get_queryset(), many=True).data; cache.set("categories:v1", data, 300)
        return Response(data)
    def _bust(self):
        from django.core.cache import cache; cache.delete("categories:v1")
    def perform_create(self, s): s.save(); self._bust()
    def perform_update(self, s): s.save(); self._bust()
    def perform_destroy(self, i): i.delete(); self._bust()
    serializer_class = CategorySerializer
    pagination_class = None
    def get_permissions(self):
        return [permissions.AllowAny()] if self.request.method in permissions.SAFE_METHODS else [ProductWrite()]


class BrandView(APIView):
    permission_classes = [permissions.AllowAny]
    def get(self, request): return Response(list(Brand.objects.values("id", "name")))
    def post(self, request):
        if not has_area(request.user, "products"): return Response(status=403)
        b, _ = Brand.objects.get_or_create(name=request.data["name"]); return Response({"id": b.id, "name": b.name}, status=201)


# ---------- Inventory ----------
class InventoryView(APIView):
    permission_classes = [AreaPermission("inventory", "products_read")]
    def get(self, request):
        qs = Inventory.objects.select_related("variant__product")
        if request.query_params.get("low"): qs = [i for i in qs if i.is_low]
        return Response([{"id": i.id, "sku": i.variant.sku, "product": i.variant.product.name, "size": i.variant.size,
                          "color": i.variant.color, "opening": i.opening_stock, "available": i.available_stock,
                          "reserved": i.reserved_stock, "sold": i.sold_stock, "returned": i.returned_stock,
                          "threshold": i.low_stock_threshold, "low": i.is_low} for i in qs])
    def patch(self, request, pk):
        from rest_framework.generics import get_object_or_404
        inv = get_object_or_404(Inventory, pk=pk)
        with transaction.atomic():
            if "add_stock" in request.data:
                n = int(request.data["add_stock"])
                if n < 0: return Response({"detail": "add_stock must be >= 0"}, status=400)
                Inventory.objects.filter(pk=pk).update(available_stock=F("available_stock") + n)
            if "low_stock_threshold" in request.data:
                Inventory.objects.filter(pk=pk).update(low_stock_threshold=int(request.data["low_stock_threshold"]))
        inv.refresh_from_db(); return Response({"available": inv.available_stock, "threshold": inv.low_stock_threshold})
