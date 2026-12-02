from django.contrib import admin
from .models import Category, Topic, Post, Vote, Notification, Report
# Register your models here.


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    # ستون‌های قابل مشاهده در فهرست دسته‌بندی‌ها
    list_display = ("name", "slug", "is_active", "created_at")

    # فیلترهای کناری
    list_filter = ("is_active", "created_at")

    # جست‌وجو در نام و توضیحات
    search_fields = ("name", "description")

    # ساخت خودکار نامک از روی نام دسته‌بندی
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    # اطلاعات اصلی موضوعات در فهرست
    list_display = (
        "title", "category", "author",
        "is_solved", "is_closed", "created_at"
    )

    list_filter = ("category", "is_solved", "is_closed", "created_at")
    search_fields = ("title", "content", "author__phone")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    # نمایش پاسخ‌ها و وضعیت تأیید آن‌ها
    list_display = (
        "id", "topic", "author",
        "parent", "is_accepted", "is_approved", "created_at"
    )

    list_filter = ("is_accepted", "is_approved", "created_at")
    search_fields = ("content", "author__phone", "topic__title")


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("user", "post", "value", "created_at")
    list_filter = ("value", "created_at")
    search_fields = ("user__phone", "post__content")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "recipient", "actor", "notification_type",
        "is_read", "created_at"
    )

    list_filter = ("notification_type", "is_read", "created_at")
    search_fields = ("recipient__phone", "actor__phone")


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        "id", "reporter", "reason",
        "status", "created_at"
    )

    list_filter = ("reason", "status", "created_at")
    search_fields = (
        "reporter__phone",
        "description",
        "topic__title",
        "post__content"
    )