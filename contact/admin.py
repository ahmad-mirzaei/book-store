
from django.contrib import admin, messages
from django.utils.html import format_html

from unfold.admin import ModelAdmin

from .models import ContactMessage


# ==================================================
# ابزار نمایش وضعیت
# ==================================================

def status_badge(text, background, color):
    return format_html(
        '<span style="display:inline-block; padding:4px 9px; '
        'border-radius:6px; background:{}; color:{}; '
        'font-size:11px; font-weight:600; white-space:nowrap;">'
        '{}</span>',
        background,
        color,
        text,
    )


# ==================================================
# مدیریت پیام‌های تماس
# ==================================================

@admin.register(ContactMessage)
class ContactMessageAdmin(ModelAdmin):

    actions = (
        "mark_as_read",
        "mark_as_unread",
    )

    list_display = (
        "name",
        "user",
        "email",
        "subject",
        "is_read",       # اضافه شود
        "message_preview",
        "read_status",
        "created_at",
    )

    list_display_links = (
        "name",
    )

    list_filter = (
        "is_read",
        "created_at",
    )

    search_fields = (
        "name",
        "email",
        "subject",
        "message",
        "user__full_name",
        "user__phone",
    )

    list_editable = (
        "is_read",
    )

    list_select_related = (
        "user",
    )

    readonly_fields = (
        "created_at",
    )

    ordering = (
        "is_read",
        "-created_at",
    )

    list_per_page = 25

    date_hierarchy = "created_at"

    save_on_top = True

    @admin.display(description="متن پیام")
    def message_preview(self, obj):
        if not obj.message:
            return "—"

        text = " ".join(obj.message.split())

        if len(text) > 55:
            text = text[:55] + "..."

        return text

    @admin.display(description="وضعیت", ordering="is_read")
    def read_status(self, obj):
        if obj.is_read:
            return status_badge(
                "خوانده شده",
                "#DCFCE7",
                "#166534",
            )

        return status_badge(
            "جدید / خوانده نشده",
            "#FEF3C7",
            "#92400E",
        )

    @admin.action(description="علامت‌گذاری به‌عنوان خوانده‌شده")
    def mark_as_read(self, request, queryset):
        updated = queryset.update(is_read=True)

        self.message_user(
            request,
            f"{updated} پیام خوانده‌شده علامت‌گذاری شد.",
            messages.SUCCESS,
        )

    @admin.action(description="علامت‌گذاری به‌عنوان خوانده‌نشده")
    def mark_as_unread(self, request, queryset):
        updated = queryset.update(is_read=False)

        self.message_user(
            request,
            f"{updated} پیام خوانده‌نشده علامت‌گذاری شد.",
            messages.SUCCESS,
        )
