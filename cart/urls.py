from django.urls import path
from . import views as v
urlpatterns = [
    path("cart/", v.CartView.as_view()), path("cart/add/", v.CartAddView.as_view()),
    path("cart/update/", v.CartUpdateView.as_view()), path("cart/remove/", v.CartRemoveView.as_view()),
    path("wishlist/", v.WishlistView.as_view()), path("wishlist/add/", v.WishlistAddView.as_view()),
    path("wishlist/remove/", v.WishlistRemoveView.as_view()), path("wishlist/move-to-cart/", v.WishlistToCartView.as_view()),
]
