from django.urls import path
from . import views as v
urlpatterns = [
    path("orders/", v.OrderListCreate.as_view()), path("orders/<int:pk>/", v.OrderDetail.as_view()),
    path("orders/<int:pk>/cancel/", v.OrderCancel.as_view()), path("orders/<int:pk>/return/", v.ReturnCreate.as_view()),
    path("returns/", v.MyReturns.as_view()),
    path("payment/create/", v.PaymentCreate.as_view()), path("payment/verify/", v.PaymentVerify.as_view()),
    path("admin/orders/", v.AdminOrders.as_view()), path("admin/orders/<int:pk>/status/", v.AdminOrderStatus.as_view()),
    path("admin/returns/", v.AdminReturns.as_view()), path("admin/returns/<int:pk>/", v.AdminReturns.as_view()),
]
