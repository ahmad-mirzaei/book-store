
from django.contrib import admin
from django.utils.html import format_html
from django_jalali.templatetags.jformat import jformat

from unfold.admin import ModelAdmin

from .models import Notification
from django.http import Http404
from django.shortcuts import render
from django.urls import path, reverse


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):

    list_display = (
        "title",
        "display_recipient",
        "display_notification_type",
        "detail_link",
        "display_read_status",
        "display_created_at",
    )

    list_display_links = ("title",)

    list_filter = (
        "notification_type",
        "is_read",
        "created_at",
    )

    search_fields = (
        "title",
        "message",
        "recipient__phone",
        "recipient__full_name",
    )

    readonly_fields = (
        "created_at",
    )

    actions = (
        "mark_as_read",
        "mark_as_unread",
    )

    list_select_related = ("recipient",)

    list_per_page = 25
    ordering = ("-created_at",)
    date_hierarchy = "created_at"

    # -----------------------------
    # دریافت‌کننده
    # -----------------------------

    @admin.display(description="دریافت‌کننده", ordering="recipient__full_name")
    def display_recipient(self, obj):
        name = obj.recipient.full_name or "بدون نام"
        phone = obj.recipient.phone

        return format_html(
            '<div style="display:flex;flex-direction:column;gap:3px;">'
            '<span style="font-weight:700;color:var(--color-base-900);">{}</span>'
            '<span style="font-size:11px;color:var(--color-base-500);direction:ltr;text-align:right;">{}</span>'
            '</div>',
            name,
            phone,
        )

        # -----------------------------
    # صفحه جزئیات اعلان
    # -----------------------------

    def get_urls(self):
        custom_urls = [
            path(
                "<path:object_id>/detail/",
                self.admin_site.admin_view(self.detail_view),
                name="notifications_notification_detail",
            ),
        ]

        return custom_urls + super().get_urls()

    @admin.display(description="جزئیات")
    def detail_link(self, obj):
        url = reverse(
            "admin:notifications_notification_detail",
            args=[obj.pk],
        )

        return format_html(
            '<a href="{}" class="book-detail-link">'
            '<span class="material-symbols-outlined">visibility</span>'
            '<span>مشاهده</span>'
            '</a>',
            url,
        )

    def detail_view(self, request, object_id):
        notification = self.get_object(request, object_id)

        if notification is None:
            raise Http404("اعلان موردنظر پیدا نشد.")

        if not self.has_view_permission(request, notification):
            raise Http404

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": notification,
            "title": f"جزئیات اعلان: {notification.title}",
            "notification": notification,
            "change_url": reverse(
                "admin:notifications_notification_change",
                args=[notification.pk],
            ),
            "changelist_url": reverse(
                "admin:notifications_notification_changelist"
            ),
            "has_change_permission": self.has_change_permission(
                request, notification
            ),
        }

        request.current_app = self.admin_site.name

        return render(
            request,
            "admin/notifications/notification/notification_detail.html",
            context,
        )
    # -----------------------------
    # نوع اعلان
    # -----------------------------

    @admin.display(description="نوع اعلان")
    def display_notification_type(self, obj):
        notification_types = {
            "ticket_new": ("تیکت جدید", "info"),
            "ticket_reply": ("پاسخ تیکت", "info"),
            "forum_topic_approved": ("تأیید موضوع انجمن", "success"),
            "forum_post_approved": ("تأیید پاسخ انجمن", "success"),
            "exercise_approved": ("تأیید پاسخ تمرین", "success"),
            "exercise_rejected": ("رد پاسخ تمرین", "danger"),
        }

        label, color = notification_types.get(
            obj.notification_type,
            (obj.get_notification_type_display(), "neutral"),
        )

        colors = {
            "success": ("#DCFCE7", "#166534"),
            "info": ("#DBEAFE", "#1E40AF"),
            "danger": ("#FEE2E2", "#991B1B"),
            "neutral": ("#F1F5F9", "#475569"),
        }

        background, foreground = colors[color]

        return format_html(
            '<span style="display:inline-block;padding:5px 10px;'
            'border-radius:7px;background:{};color:{};'
            'font-size:11px;font-weight:700;white-space:nowrap;">{}</span>',
            background,
            foreground,
            label,
        )

    # -----------------------------
    # وضعیت خوانده‌شدن
    # -----------------------------

    @admin.display(description="وضعیت", ordering="is_read")
    def display_read_status(self, obj):

        if obj.is_read:
            background = "#DCFCE7"
            foreground = "#166534"
            label = "خوانده‌شده"
        else:
            background = "#FEF3C7"
            foreground = "#92400E"
            label = "خوانده‌نشده"

        return format_html(
            '<span style="display:inline-block;padding:5px 10px;'
            'border-radius:7px;background:{};color:{};'
            'font-size:11px;font-weight:700;white-space:nowrap;">{}</span>',
            background,
            foreground,
            label,
        )

    # -----------------------------
    # تاریخ ایجاد
    # -----------------------------

    @admin.display(description="تاریخ ثبت", ordering="created_at")
    def display_created_at(self, obj):
        return jformat(obj.created_at, "%Y/%m/%d - %H:%M")

    # -----------------------------
    # اکشن‌ها
    # -----------------------------

    @admin.action(description="علامت‌گذاری به‌عنوان خوانده‌شده")
    def mark_as_read(self, request, queryset):
        updated = queryset.filter(is_read=False).update(is_read=True)

        self.message_user(
            request,
            f"{updated} اعلان به‌عنوان خوانده‌شده علامت‌گذاری شد.",
        )

    @admin.action(description="علامت‌گذاری به‌عنوان خوانده‌نشده")
    def mark_as_unread(self, request, queryset):
        updated = queryset.filter(is_read=True).update(is_read=False)

        self.message_user(
            request,
            f"{updated} اعلان به‌عنوان خوانده‌نشده علامت‌گذاری شد.",
        )
