from django.contrib import admin
from .models import *

class VariantInline(admin.TabularInline): model = ProductVariant; extra = 0
class ImageInline(admin.TabularInline): model = ProductImage; extra = 0

@admin.register(Product)
class PA(admin.ModelAdmin):
    list_display = ("name", "category", "brand", "discount_percent", "is_active", "is_featured")
    list_filter = ("is_active", "is_featured", "category", "brand"); search_fields = ("name",)
    inlines = [VariantInline, ImageInline]

@admin.register(Inventory)
class IA(admin.ModelAdmin):
    list_display = ("variant", "available_stock", "reserved_stock", "sold_stock", "returned_stock", "low_stock_threshold")

@admin.register(Review)
class RA(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "is_approved"); list_filter = ("is_approved",)
admin.site.register([Category, SubCategory, Brand, ProductVariant, ProductImage, ReviewImage, ReviewVote])
