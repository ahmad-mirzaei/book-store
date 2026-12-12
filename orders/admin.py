
from django.contrib import admin
from django.utils.html import format_html

from unfold.admin import ModelAdmin, TabularInline

from .models import Order, OrderItem


# ==================================================
# اقلام سفارش
# ==================================================

class OrderItemInline(TabularInline):

    model = OrderItem

    extra = 0
    tab = True
    can_delete = False

    verbose_name = "آیتم سفارش"
    verbose_name_plural = "اقلام سفارش"

    fields = (
        "book",
        "quantity",
        "price",
    )

    readonly_fields = (
        "book",
        "quantity",
        "price",
    )


# ==================================================
# مدیریت سفارش‌ها
# ==================================================

@admin.register(Order)
class OrderAdmin(ModelAdmin):

    list_display = (
        "display_id",
        "customer_name",
        "phone",
        "display_total_price",
        "status_badge",
        "tracking_code",
        "created_at_jalali",
    )

    list_display_links = (
        "display_id",
        "tracking_code",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "=id",
        "tracking_code",
        "full_name",
        "phone",
    )

    readonly_fields = (
        "full_name",
        "phone",
        "address",
        "postal_code",
        "created_at",
        "tracking_code",
        "display_total_price",
    )

    fields = (
        "tracking_code",
        "status",
        "full_name",
        "phone",
        "address",
        "postal_code",
        "display_total_price",
        "created_at",
    )

    inlines = (
        OrderItemInline,
    )

    ordering = (
        "-created_at",
    )

    list_per_page = 25

    date_hierarchy = "created_at"

    list_select_related = (
        "user",
    )

    save_on_top = True

    # ----------------------------------------------
    # شناسه سفارش
    # ----------------------------------------------

    @admin.display(
        description="شناسه سفارش",
        ordering="id",
    )
    def display_id(self, obj):
        return format_html(
            '<span style="font-weight:800; color:var(--color-primary-600);">'
            '#{}'
            '</span>',
            obj.id,
        )

    # ----------------------------------------------
    # نام مشتری
    # ----------------------------------------------

    @admin.display(
        description="نام مشتری",
        ordering="full_name",
    )
    def customer_name(self, obj):
        return obj.full_name or "—"

    # ----------------------------------------------
    # مبلغ سفارش
    # ----------------------------------------------

    @admin.display(
        description="مبلغ سفارش",
    )
    def display_total_price(self, obj):
        return format_html(
            '<span style="font-weight:800; white-space:nowrap;">'
            '{} تومان'
            '</span>',
            f"{obj.get_total_price():,}",
        )

    # ----------------------------------------------
    # وضعیت سفارش
    # ----------------------------------------------

    @admin.display(
        description="وضعیت سفارش",
        ordering="status",
    )
    def status_badge(self, obj):

        styles = {
            "pending": (
                "#FFF4D6",
                "#9A6700",
                "در انتظار پرداخت",
            ),
            "paid": (
                "#DCFCE7",
                "#166534",
                "پرداخت شده",
            ),
            "cancelled": (
                "#FEE2E2",
                "#991B1B",
                "لغو شده",
            ),
        }

        background, color, label = styles.get(
            obj.status,
            (
                "#F1F5F9",
                "#475569",
                obj.get_status_display(),
            ),
        )

        return format_html(
            '<span style="'
            'display:inline-flex;'
            'align-items:center;'
            'justify-content:center;'
            'padding:5px 12px;'
            'border-radius:20px;'
            'background:{};'
            'color:{};'
            'font-size:11px;'
            'font-weight:700;'
            'white-space:nowrap;'
            '">{}</span>',
            background,
            color,
            label,
        )

    # ----------------------------------------------
    # تاریخ شمسی
    # ----------------------------------------------

    @admin.display(
        description="تاریخ ثبت سفارش",
        ordering="created_at",
    )
    def created_at_jalali(self, obj):
        return obj.created_at_jalali
