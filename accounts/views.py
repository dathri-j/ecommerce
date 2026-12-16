from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db.models import Count, Sum
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .models import Address, AuditLog, Notification, audit
from .permissions import AreaPermission, user_roles
from .serializers import AddressSerializer, ProfileSerializer, RegisterSerializer

User = get_user_model()


class ScopedAuth:
    throttle_scope = "auth"


def _send_link(user, kind):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    link = f"{settings.SITE_URL}/#/{kind}/{uid}/{token}"
    from .tasks import send_email_task
    subject = {"verify": "Verify your VELORA email", "reset": "Reset your VELORA password"}.get(kind, f"VELORA {kind} link")
    body = f"Hello from VELORA – Everything You Love, All in One Place.\n\nUse this link: {link}\n\nIf you didn't request this, you can ignore this email."
    send_email_task.delay(subject, body, user.email)
    return uid, token


class RegisterView(ScopedAuth, generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    def perform_create(self, s):
        u = s.save(); _send_link(u, "verify")


class LoginView(ScopedAuth, TokenObtainPairView):
    permission_classes = [permissions.AllowAny]


class RefreshView(ScopedAuth, TokenRefreshView):
    permission_classes = [permissions.AllowAny]


class LogoutView(APIView):
    def post(self, request):
        try:
            RefreshToken(request.data.get("refresh", "")).blacklist()
        except Exception:
            return Response({"detail": "Invalid token"}, status=400)
        return Response(status=204)


def _user_from_uid(uid, token):
    try:
        u = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except Exception:
        return None
    return u if default_token_generator.check_token(u, token) else None


class VerifyEmailView(ScopedAuth, APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        u = _user_from_uid(request.data.get("uid", ""), request.data.get("token", ""))
        if not u: return Response({"detail": "Invalid or expired link"}, status=400)
        u.email_verified = True; u.save(); return Response({"detail": "Email verified"})


class ForgotPasswordView(ScopedAuth, APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        u = User.objects.filter(email__iexact=request.data.get("email", "")).first()
        if u: _send_link(u, "reset")
        return Response({"detail": "If the email exists, a reset link was sent."})


class ResetPasswordView(ScopedAuth, APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        u = _user_from_uid(request.data.get("uid", ""), request.data.get("token", ""))
        if not u: return Response({"detail": "Invalid or expired link"}, status=400)
        validate_password(request.data.get("password", ""), u)
        u.set_password(request.data["password"]); u.save()
        return Response({"detail": "Password reset"})


class ChangePasswordView(APIView):
    def post(self, request):
        u = request.user
        if not u.check_password(request.data.get("old_password", "")):
            return Response({"detail": "Old password incorrect"}, status=400)
        validate_password(request.data.get("new_password", ""), u)
        u.set_password(request.data["new_password"]); u.save()
        return Response({"detail": "Password changed"})


class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ProfileSerializer
    def get_object(self): return self.request.user
    def retrieve(self, request, *a, **k):
        data = self.get_serializer(request.user).data
        data["roles"] = sorted(user_roles(request.user)); data["is_staff"] = request.user.is_staff
        return Response(data)


class AddressViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AddressSerializer
    def get_queryset(self): return Address.objects.filter(user=self.request.user)
    def perform_create(self, s): s.save(user=self.request.user)


class NotificationListView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def get(self, request):
        qs = Notification.objects.filter(user=request.user)[:50]
        return Response([{"id": n.id, "message": n.message, "is_read": n.is_read, "created_at": n.created_at} for n in qs])


# ---------- Admin: customers ----------
class AdminCustomerListView(APIView):
    permission_classes = [AreaPermission("customers")]
    def get(self, request):
        q = request.query_params.get("q", "")
        qs = User.objects.filter(is_staff=False)
        if q:
            from django.db.models import Q
            qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))
        qs = qs.annotate(order_count=Count("orders"), spent=Sum("orders__total", filter=__import__("django.db.models", fromlist=["Q"]).Q(orders__payment_status="SUCCESS")))[:200]
        return Response([{"id": u.id, "username": u.username, "email": u.email, "is_blocked": u.is_blocked,
                          "orders": u.order_count, "spent": str(u.spent or 0), "joined": u.date_joined} for u in qs])


class AdminBlockView(APIView):
    permission_classes = [AreaPermission("customers")]
    def post(self, request, pk):
        u = generics.get_object_or_404(User, pk=pk, is_staff=False)
        u.is_blocked = bool(request.data.get("blocked", True))
        u.is_active = not u.is_blocked; u.save()
        audit(request.user, "block" if u.is_blocked else "unblock", f"user {u.pk}")
        return Response({"id": u.id, "is_blocked": u.is_blocked})


class AdminActivityView(APIView):
    permission_classes = [AreaPermission("customers")]
    def get(self, request):
        return Response([{"actor": a.actor_id, "action": a.action, "detail": a.detail, "at": a.created_at}
                         for a in AuditLog.objects.all()[:100]])
