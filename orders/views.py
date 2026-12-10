from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.models import Address, audit
from accounts.permissions import AreaPermission, has_area
from products.validators import validate_image
from . import services as svc
from .models import Order, Payment, ReturnRequest


def order_dict(o):
    return {"id": o.id, "number": o.number, "status": o.status, "payment_status": o.payment_status,
            "items": [{"product": i.product_name, "sku": i.sku, "quantity": i.quantity, "unit_price": str(i.unit_price),
                       "line_total": str(i.line_total)} for i in o.items.all()],
            "mrp_total": str(o.mrp_total), "subtotal": str(o.subtotal), "discount": str(o.discount), "tax": str(o.tax),
            "shipping": str(o.shipping_fee), "total": str(o.total), "coupon": o.coupon_code,
            "shipping_address": o.shipping_address, "billing_address": o.billing_address, "created_at": o.created_at,
            "timeline": [{"status": e.status, "note": e.note, "at": e.created_at} for e in o.events.all()],
            "payments": [{"id": p.id, "status": p.status, "ref": p.transaction_ref, "amount": str(p.amount)} for p in o.payments.all()],
            "customer": o.user.username}


def _qs():
    return Order.objects.select_related("user").prefetch_related("items", "events", "payments")


class OrderListCreate(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        return Response([order_dict(o) for o in _qs().filter(user=request.user)])
    def post(self, request):
        ship = get_object_or_404(Address, pk=request.data.get("shipping_address_id"), user=request.user)
        bill = get_object_or_404(Address, pk=request.data.get("billing_address_id") or ship.pk, user=request.user)
        try: o = svc.place_order(request.user, ship, bill, request.data.get("coupon_code", ""))
        except svc.OrderError as e: return Response({"detail": str(e)}, status=400)
        return Response(order_dict(_qs().get(pk=o.pk)), status=201)


class OrderDetail(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request, pk):
        o = get_object_or_404(_qs(), pk=pk, user=request.user)   # users can only ever see their own orders
        return Response(order_dict(o))


class OrderCancel(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, pk):
        o = get_object_or_404(Order, pk=pk, user=request.user)
        try: svc.cancel_order(o)
        except svc.OrderError as e: return Response({"detail": str(e)}, status=400)
        return Response(order_dict(_qs().get(pk=pk)))


# ---- sandbox gateway: no card data ever touches the server ----
class PaymentCreate(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        o = get_object_or_404(Order, pk=request.data.get("order_id"), user=request.user, status="PLACED")
        p = o.payments.filter(status="PENDING").first()
        return Response({"payment_id": p.id, "order_id": o.id, "amount": str(p.amount), "transaction_ref": p.transaction_ref,
                         "sandbox": True, "hint": "POST /api/payment/verify/ with outcome=success|failure"})


class PaymentVerify(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        p = get_object_or_404(Payment, pk=request.data.get("payment_id"), user=request.user)
        # amount is taken from DB; a client-supplied amount must match or it is rejected
        if "amount" in request.data and str(request.data["amount"]) != str(p.amount):
            return Response({"detail": "Amount mismatch."}, status=400)
        try: o = svc.confirm_payment(p.order, success=request.data.get("outcome", "success") == "success")
        except svc.OrderError as e: return Response({"detail": str(e)}, status=400)
        return Response(order_dict(_qs().get(pk=o.pk)))


class ReturnCreate(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, pk):
        o = get_object_or_404(Order, pk=pk, user=request.user)
        ev = request.FILES.get("evidence")
        if ev: validate_image(ev)
        try: r = svc.request_return(o, request.data.get("reason", "")[:200], request.data.get("details", ""), ev)
        except svc.OrderError as e: return Response({"detail": str(e)}, status=400)
        return Response({"id": r.id, "status": r.status}, status=201)

class MyReturns(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        return Response([{"id": r.id, "order": r.order.number, "reason": r.reason, "status": r.status}
                         for r in ReturnRequest.objects.filter(order__user=request.user)])


# ---------------- admin ----------------
class AdminOrders(APIView):
    permission_classes = [AreaPermission("orders", "orders_read")]
    def get(self, request):
        qs = _qs()
        if s := request.query_params.get("status"): qs = qs.filter(status=s)
        if c := request.query_params.get("customer"): qs = qs.filter(user_id=c)
        return Response([order_dict(o) for o in qs[:200]])


class AdminOrderStatus(APIView):
    permission_classes = [AreaPermission("orders")]
    def post(self, request, pk):
        o = get_object_or_404(Order, pk=pk)
        try:
            if request.data.get("status") == "CANCELLED": svc.cancel_order(o)
            else: svc.advance_order(o, request.data.get("status"), request.data.get("note", ""))
        except svc.OrderError as e: return Response({"detail": str(e)}, status=400)
        audit(request.user, "order_status", f"{o.number} -> {request.data.get('status')}")
        return Response(order_dict(_qs().get(pk=pk)))


class AdminReturns(APIView):
    permission_classes = [AreaPermission("returns")]
    def get(self, request):
        return Response([{"id": r.id, "order": r.order.number, "reason": r.reason, "status": r.status,
                          "evidence": r.evidence.url if r.evidence else None} for r in ReturnRequest.objects.all()[:200]])
    def post(self, request, pk):
        rr = get_object_or_404(ReturnRequest, pk=pk)
        try: svc.update_return(rr, request.data.get("status"))
        except svc.OrderError as e: return Response({"detail": str(e)}, status=400)
        audit(request.user, "return_status", f"{rr.pk} -> {request.data.get('status')}")
        rr.refresh_from_db(); return Response({"id": rr.id, "status": rr.status})
