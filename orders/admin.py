from django.contrib import admin
from .models import *
class ItemInline(admin.TabularInline): model = OrderItem; extra = 0; readonly_fields = ("unit_price",)
@admin.register(Order)
class OA(admin.ModelAdmin):
    list_display = ("number", "user", "status", "payment_status", "total", "created_at"); list_filter = ("status", "payment_status")
    inlines = [ItemInline]
admin.site.register([Payment, OrderEvent, Shipment, ReturnRequest, Refund])
