
from django.contrib import admin
from .models import Category, Topic, Post, Vote, Notification


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    actions = ["approve_topics"]

    @admin.action(description="تأیید سؤال‌های انتخاب‌شده")
    def approve_topics(self, request, queryset):
        queryset.update(is_approved=True)

    list_display = (
        "title", "category", "author",
        "is_approved", "is_solved", "is_closed", "created_at"
    )
    list_filter = (
        "is_approved", "category", "is_solved", "is_closed", "created_at"
    )
    search_fields = ("title", "content", "author__phone")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    actions = ["approve_posts"]

    @admin.action(description="تأیید پاسخ‌های انتخاب‌شده")
    def approve_posts(self, request, queryset):
        queryset.update(is_approved=True)

    list_display = (
        "id", "topic", "author",
        "is_accepted", "is_approved", "created_at"
    )
    list_filter = ("is_accepted", "is_approved", "created_at")
    search_fields = ("content", "author__phone", "topic__title")


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("user", "topic", "post", "value", "created_at")
    list_filter = ("value", "created_at")
    search_fields = ("user__phone", "topic__title", "post__content")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "recipient", "actor", "notification_type",
        "is_read", "created_at"
    )
    list_filter = ("notification_type", "is_read", "created_at")
    search_fields = ("recipient__phone", "actor__phone")
