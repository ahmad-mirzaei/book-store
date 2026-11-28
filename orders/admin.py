from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    verbose_name = "سفارش"
    verbose_name_plural ="سفارش ها"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
    "display_id",
    "full_name",
    "phone",
    "status",
    "tracking_code",
    "created_at_jalali",
    )
    
    readonly_fields = (
    "full_name",
    "phone",
    "address",
    "postal_code",
    "created_at",
)
    search_fields = (
    "tracking_code",
    "full_name",
    "phone",
)

    list_filter = ("status", "created_at")
    inlines = [OrderItemInline]
    search_fields = ("full_name", "phone")
    
    @admin.display(description="تاریخ ایجاد")
    def created_at_jalali(self, obj):
        return obj.created_at_jalali
    
    
    @admin.display(description="شناسه کاربر")
    def display_id(self, obj):
        return obj.id