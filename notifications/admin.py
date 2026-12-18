from django.contrib import admin
from django.utils.html import format_html

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'recipient',
        'display_notification_type',
        'display_read_status',
        'display_created_at',
    )

    list_filter = (
        'notification_type',
        'is_read',
        'created_at',
    )

    search_fields = (
        'title',
        'message',
        'recipient__phone',
        'recipient__full_name',
    )

    readonly_fields = (
        'created_at',
    )

    actions = (
        'mark_as_read',
        'mark_as_unread',
    )

    list_per_page = 25
    ordering = ('-created_at',)

    @admin.display(description='نوع اعلان')
    def display_notification_type(self, obj):
        notification_types = {
            'ticket_new': 'تیکت جدید',
            'ticket_reply': 'پاسخ پشتیبانی',
            'forum_topic_approved': 'تأیید موضوع انجمن',
            'forum_post_approved': 'تأیید پاسخ انجمن',
            'exercise_approved': 'تأیید تمرین',
            'exercise_rejected': 'رد تمرین',
        }

        return notification_types.get(
            obj.notification_type,
            obj.get_notification_type_display()
        )

    @admin.display(description='وضعیت')
    def display_read_status(self, obj):
        if obj.is_read:
            return format_html(
                '<span style="color: #198754; font-weight: 700;">{}</span>',
                'خوانده‌شده'
            )

        return format_html(
            '<span style="color: #DC3545; font-weight: 700;">{}</span>',
            'خوانده‌نشده'
        )

    @admin.action(description='علامت‌گذاری به‌عنوان خوانده‌شده')
    def mark_as_read(self, request, queryset):
        updated = queryset.filter(is_read=False).update(is_read=True)

        self.message_user(
            request,
            f'{updated} اعلان به‌عنوان خوانده‌شده علامت‌گذاری شد.'
        )

    @admin.action(description='علامت‌گذاری به‌عنوان خوانده‌نشده')
    def mark_as_unread(self, request, queryset):
        updated = queryset.filter(is_read=True).update(is_read=False)

        self.message_user(
            request,
            f'{updated} اعلان به‌عنوان خوانده‌نشده علامت‌گذاری شد.'
        )

    @admin.display(description='تاریخ ثبت', ordering='created_at')
    def display_created_at(self, obj):
        from django_jalali.templatetags.jformat import jformat

        return jformat(obj.created_at, "%Y/%m/%d - %H:%M")