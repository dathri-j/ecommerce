from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from products.models import Product, ProductVariant
from .models import Cart, CartItem, Wishlist, WishlistItem
from .services import cart_lines, compute_totals


def _serialize(user):
    lines = cart_lines(user, include_saved=True)
    active = [l for l in lines if not l["item"].saved_for_later]
    def row(l):
        v = l["variant"]; inv = getattr(v, "inventory", None)
        return {"item_id": l["item"].id, "variant_id": v.id, "product": v.product.name, "product_id": v.product_id,
                "sku": v.sku, "size": v.size, "color": v.color, "unit_price": str(l["price"]), "mrp": str(v.price),
                "quantity": l["qty"], "line_total": str(l["price"] * l["qty"]),
                "in_stock": bool(inv and inv.available_stock >= l["qty"]), "available": inv.available_stock if inv else 0}
    return {"items": [row(l) for l in active],
            "saved_for_later": [row(l) for l in lines if l["item"].saved_for_later],
            "totals": {k: str(v) for k, v in compute_totals(active).items()}}


class CartView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request): return Response(_serialize(request.user))


class CartAddView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        # NOTE: any "price" sent by client is ignored on purpose.
        v = get_object_or_404(ProductVariant, pk=request.data.get("variant_id"), is_active=True, product__is_active=True)
        try: qty = int(request.data.get("quantity", 1))
        except (TypeError, ValueError): return Response({"detail": "Invalid quantity"}, status=400)
        if qty < 1: return Response({"detail": "Invalid quantity"}, status=400)
        cart, _ = Cart.objects.get_or_create(user=request.user)
        item, _ = CartItem.objects.get_or_create(cart=cart, variant=v, defaults={"quantity": 0})
        new_qty = item.quantity + qty
        if new_qty > v.inventory.available_stock:
            if item.quantity == 0: item.delete()
            return Response({"detail": f"Only {v.inventory.available_stock} in stock"}, status=400)
        item.quantity = new_qty; item.saved_for_later = False; item.save()
        return Response(_serialize(request.user), status=201)


class CartUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def patch(self, request):
        item = get_object_or_404(CartItem, pk=request.data.get("item_id"), cart__user=request.user)
        if "quantity" in request.data:
            q = int(request.data["quantity"])
            if q < 1: item.delete(); return Response(_serialize(request.user))
            if q > item.variant.inventory.available_stock:
                return Response({"detail": f"Only {item.variant.inventory.available_stock} in stock"}, status=400)
            item.quantity = q
        if "saved_for_later" in request.data:
            item.saved_for_later = bool(request.data["saved_for_later"])
        item.save(); return Response(_serialize(request.user))


class CartRemoveView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def delete(self, request):
        CartItem.objects.filter(pk=request.data.get("item_id") or request.query_params.get("item_id"), cart__user=request.user).delete()
        return Response(_serialize(request.user))


class WishlistView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        wl, _ = Wishlist.objects.get_or_create(user=request.user)
        return Response([{"id": i.id, "product_id": i.product_id, "name": i.product.name} for i in wl.items.select_related("product")])


class WishlistAddView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        p = get_object_or_404(Product, pk=request.data.get("product_id"), is_active=True)
        wl, _ = Wishlist.objects.get_or_create(user=request.user)
        _, created = WishlistItem.objects.get_or_create(wishlist=wl, product=p)
        return Response({"added": created}, status=201 if created else 200)


class WishlistRemoveView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def delete(self, request):
        WishlistItem.objects.filter(wishlist__user=request.user, product_id=request.data.get("product_id")).delete()
        return Response(status=204)


class WishlistToCartView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    @transaction.atomic
    def post(self, request):
        p = get_object_or_404(Product, pk=request.data.get("product_id"), is_active=True)
        v = get_object_or_404(ProductVariant, pk=request.data.get("variant_id"), product=p, is_active=True)
        if v.inventory.available_stock < 1: return Response({"detail": "Out of stock"}, status=400)
        cart, _ = Cart.objects.get_or_create(user=request.user)
        CartItem.objects.get_or_create(cart=cart, variant=v)
        WishlistItem.objects.filter(wishlist__user=request.user, product=p).delete()
        return Response(_serialize(request.user))
