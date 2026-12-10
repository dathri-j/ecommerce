from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views as v

router = DefaultRouter()
router.register("products", v.ProductViewSet, basename="product")
router.register("categories", v.CategoryViewSet, basename="category")
urlpatterns = [
    path("reviews/", v.ReviewCreateAPI.as_view()),
    path("reviews/<int:pk>/vote/", v.ReviewVoteView.as_view()),
    path("admin/reviews/", v.ReviewModerationView.as_view()),
    path("admin/reviews/<int:pk>/", v.ReviewModerationView.as_view()),
    path("brands/", v.BrandView.as_view()),
    path("admin/inventory/", v.InventoryView.as_view()),
    path("admin/inventory/<int:pk>/", v.InventoryView.as_view()),
    path("", include(router.urls)),
]
