from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Order, OrderItem, Product, ProductImage, ProductSize


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 2


class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 4


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("thumb", "name", "category", "price", "compare_price", "stock_total", "is_active", "is_featured")
    list_display_links = ("thumb", "name")
    list_editable = ("price", "is_active", "is_featured")
    list_filter = ("category", "is_active", "is_featured")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, ProductSizeInline]

    @admin.display(description="Photo")
    def thumb(self, obj):
        img = obj.images.first()
        return format_html('<img src="{}" style="height:48px;border-radius:4px">', img.image.url) if img else "-"

    @admin.display(description="Stock")
    def stock_total(self, obj):
        return sum(s.stock for s in obj.sizes.all())


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "name", "size", "price", "qty")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "name", "phone", "total", "status", "created")
    list_filter = ("status", "created")
    search_fields = ("number", "name", "phone")
    readonly_fields = ("number", "token", "subtotal", "shipping", "total", "created", "updated")
    inlines = [OrderItemInline]

    def save_model(self, request, obj, form, change):
        was_cancelled = change and Order.objects.filter(pk=obj.pk, status=Order.CANCELLED).exists()
        super().save_model(request, obj, form, change)
        if change and "status" in form.changed_data and obj.status == Order.CANCELLED and not was_cancelled:
            obj.restore_stock()
