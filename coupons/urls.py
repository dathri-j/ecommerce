from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views as v
r = DefaultRouter(); r.register("admin/coupons", v.CouponAdminViewSet, basename="admin-coupon")
urlpatterns = [path("coupons/validate/", v.ValidateCouponView.as_view()), path("", include(r.urls))]
