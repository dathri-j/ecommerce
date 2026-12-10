from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Address, AuditLog, Notification, User, UserProfile

@admin.register(User)
class U(UserAdmin):
    list_display = ("username", "email", "is_staff", "is_blocked", "email_verified")
    fieldsets = UserAdmin.fieldsets + (("Shop", {"fields": ("email_verified", "is_blocked")}),)
admin.site.register([Address, AuditLog, Notification, UserProfile])
