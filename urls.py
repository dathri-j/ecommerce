from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve
from django.views.generic import TemplateView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
    path("api/", include("products.urls")),
    path("api/", include("cart.urls")),
    path("api/", include("coupons.urls")),
    path("api/", include("orders.urls")),
    path("api/", include("analytics.urls")),
    path("", TemplateView.as_view(template_name="index.html")),
    # Serve uploaded/generated images (fine for a demo; use S3 + CDN for real traffic)
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
