from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views as v

router = DefaultRouter()
router.register("addresses", v.AddressViewSet, basename="address")
urlpatterns = [
    path("auth/register/", v.RegisterView.as_view()),
    path("auth/login/", v.LoginView.as_view()),
    path("auth/refresh/", v.RefreshView.as_view()),
    path("auth/logout/", v.LogoutView.as_view()),
    path("auth/verify-email/", v.VerifyEmailView.as_view()),
    path("auth/forgot-password/", v.ForgotPasswordView.as_view()),
    path("auth/reset-password/", v.ResetPasswordView.as_view()),
    path("auth/change-password/", v.ChangePasswordView.as_view()),
    path("auth/me/", v.ProfileView.as_view()),
    path("notifications/", v.NotificationListView.as_view()),
    path("admin/customers/", v.AdminCustomerListView.as_view()),
    path("admin/customers/<int:pk>/block/", v.AdminBlockView.as_view()),
    path("admin/activity/", v.AdminActivityView.as_view()),
    path("", include(router.urls)),
]
