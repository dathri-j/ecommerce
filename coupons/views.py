from rest_framework import permissions, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import AreaPermission
from cart.services import cart_lines
from .models import Coupon, CouponError, validate_coupon


class CouponSerializer(serializers.ModelSerializer):
    class Meta: model = Coupon; fields = "__all__"


class CouponAdminViewSet(viewsets.ModelViewSet):
    queryset = Coupon.objects.all(); serializer_class = CouponSerializer
    permission_classes = [AreaPermission("coupons")]


class ValidateCouponView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        lines = [(l["variant"], l["qty"], l["price"]) for l in cart_lines(request.user)]
        try:
            c, d = validate_coupon(request.data.get("code"), request.user, lines)
        except CouponError as e:
            return Response({"valid": False, "detail": str(e)}, status=400)
        return Response({"valid": True, "code": c.code, "discount": str(d)})
