from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, F, Sum
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek, TruncYear
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import AreaPermission
from orders.models import Order, OrderItem
from products.models import Inventory, Product

User = get_user_model()
PAID = {"payment_status": "SUCCESS"}


class Dashboard(APIView):
    permission_classes = [AreaPermission("analytics")]
    def get(self, request):
        now = timezone.now(); today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        rev = lambda qs: str(qs.aggregate(s=Sum("total"))["s"] or 0)
        paid = Order.objects.filter(**PAID)
        return Response({
            "total_sales": paid.count(), "total_orders": Order.objects.count(),
            "total_customers": User.objects.filter(is_staff=False).count(), "total_products": Product.objects.filter(is_active=True).count(),
            "low_stock_products": sum(1 for i in Inventory.objects.all() if i.is_low),
            "pending_orders": Order.objects.filter(status__in=["PLACED", "CONFIRMED", "PACKED"]).count(),
            "cancelled_orders": Order.objects.filter(status="CANCELLED").count(),
            "returned_orders": Order.objects.filter(status__in=["RETURN_REQUESTED", "RETURNED", "REFUNDED"]).count(),
            "revenue": rev(paid), "todays_revenue": rev(paid.filter(created_at__gte=today)),
            "monthly_revenue": rev(paid.filter(created_at__gte=today.replace(day=1)))})


class Sales(APIView):
    permission_classes = [AreaPermission("analytics")]
    def get(self, request):
        trunc = {"daily": TruncDay, "weekly": TruncWeek, "monthly": TruncMonth, "yearly": TruncYear}.get(request.query_params.get("period", "daily"), TruncDay)
        rows = (Order.objects.filter(**PAID).annotate(p=trunc("created_at")).values("p")
                .annotate(revenue=Sum("total"), orders=Count("id")).order_by("p"))
        return Response([{"period": r["p"], "revenue": str(r["revenue"]), "orders": r["orders"]} for r in rows])


class Products(APIView):
    permission_classes = [AreaPermission("analytics")]
    def get(self, request):
        sold = (OrderItem.objects.filter(order__payment_status="SUCCESS").values("product_name")
                .annotate(units=Sum("quantity")).order_by("-units"))
        return Response({"best_selling": list(sold[:10]), "lowest_selling": list(sold.reverse()[:10]),
            "most_viewed": list(Product.objects.order_by("-view_count").values("name", "view_count")[:10]),
            "highest_rated": list(Product.objects.annotate(avg=Avg("reviews__rating")).filter(avg__isnull=False).order_by("-avg").values("name", "avg")[:10])})


class Customers(APIView):
    permission_classes = [AreaPermission("analytics")]
    def get(self, request):
        since = timezone.now() - timedelta(days=30)
        per = User.objects.filter(is_staff=False).annotate(n=Count("orders", filter=F("orders__payment_status") == "SUCCESS") if False else Count("orders"),
                                                           spent=Sum("orders__total"))
        return Response({"new_customers_30d": User.objects.filter(is_staff=False, date_joined__gte=since).count(),
            "returning_customers": per.filter(n__gt=1).count(),
            "top_customers": list(per.order_by("-spent").values("username", "spent", "n")[:10]),
            "order_frequency_avg": per.aggregate(a=Avg("n"))["a"] or 0})
