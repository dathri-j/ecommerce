from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Address, AuditLog, Notification, User, UserProfile

@admin.register(User)
class U(UserAdmin):
    list_display = ("username", "email", "is_staff", "is_blocked", "email_verified")
    fieldsets = UserAdmin.fieldsets + (("Shop", {"fields": ("email_verified", "is_blocked")}),)
admin.site.register([Address, AuditLog, Notification, UserProfile])

# VELORA branding for the Django admin
admin.site.site_header = "VELORA Administration"
admin.site.site_title = "VELORA Admin"
admin.site.index_title = "Manage your VELORA store"
