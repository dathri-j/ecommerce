from django.contrib.auth.models import AbstractUser, Group
from django.db import models


class User(AbstractUser):
    email = models.EmailField(unique=True)
    email_verified = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)

    def save(self, *a, **k):
        if self.is_blocked:
            self.is_active = False
        super().save(*a, **k)


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)


class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    line1 = models.CharField(max_length=200)
    line2 = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80)
    postal_code = models.CharField(max_length=12)
    country = models.CharField(max_length=60, default="India")
    is_default = models.BooleanField(default=False)
    is_billing = models.BooleanField(default=False)
    is_shipping = models.BooleanField(default=True)

    def save(self, *a, **k):
        super().save(*a, **k)
        if self.is_default:
            Address.objects.filter(user=self.user).exclude(pk=self.pk).update(is_default=False)

    def as_text(self):
        return f"{self.full_name}, {self.line1} {self.line2}, {self.city}, {self.state} {self.postal_code}, {self.country}"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=300)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]


class AuditLog(models.Model):
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="+")
    action = models.CharField(max_length=100)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]


ROLE_PERMS = {
    "SUPER ADMIN": None,  # all
    "PRODUCT MANAGER": ["products", "inventory_view"],
    "ORDER MANAGER": ["orders"],
    "INVENTORY MANAGER": ["inventory"],
    "CUSTOMER SUPPORT": ["customers_view", "orders_view", "returns"],
}


def notify(user, message):
    Notification.objects.create(user=user, message=message[:300])


def audit(actor, action, detail=""):
    AuditLog.objects.create(actor=actor, action=action, detail=detail)
