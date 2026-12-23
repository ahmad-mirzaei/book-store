
from django.contrib import admin
from django.utils import timezone
from unfold.admin import ModelAdmin

from .models import Article, BlogCategory


@admin.register(BlogCategory)
class BlogCategoryAdmin(ModelAdmin):
    list_display = ("title", "slug", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "description")
    ordering = ("title",)


@admin.register(Article)
class ArticleAdmin(ModelAdmin):
    list_display = (
        "title",
        "author",
        "category",
        "status",
        "views",
        "created_at",
        "published_at",
    )

    list_filter = (
        "status",
        "category",
        "created_at",
        "published_at",
    )

    search_fields = (
        "title",
        "excerpt",
        "content",
        "author__phone",
    )

    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_per_page = 20

    readonly_fields = (
        "author",
        "created_at",
        "updated_at",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
        "published_at",
        "views",
    )

    fieldsets = (
        ("اطلاعات مقاله", {
            "fields": (
                "title",
                "slug",
                "author",
                "category",
                "excerpt",
                "content",
                "cover",
            )
        }),
        ("وضعیت انتشار", {
            "fields": (
                "status",
                "rejection_reason",
            )
        }),
        ("اطلاعات بررسی و انتشار", {
            "fields": (
                "reviewed_by",
                "reviewed_at",
                "submitted_at",
                "published_at",
            )
        }),
        ("اطلاعات سیستمی", {
            "fields": (
                "created_at",
                "updated_at",
                "views",
            )
        }),
    )

    actions = ("approve_articles",)

    @admin.action(description="تأیید و انتشار مقالات انتخاب‌شده")
    def approve_articles(self, request, queryset):
        now = timezone.now()
        updated = 0

        for article in queryset:
            if article.status == Article.Status.PUBLISHED:
                continue

            article.status = Article.Status.PUBLISHED
            article.reviewed_by = request.user
            article.reviewed_at = now
            article.published_at = now
            article.rejection_reason = ""

            article.save(update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "published_at",
                "rejection_reason",
                "updated_at",
            ])

            updated += 1

        self.message_user(
            request,
            f"{updated} مقاله با موفقیت منتشر شد."
        )

    def save_model(self, request, obj, form, change):
        now = timezone.now()

        if change:
            old_obj = Article.objects.get(pk=obj.pk)

            if obj.status != old_obj.status:
                obj.reviewed_by = request.user
                obj.reviewed_at = now

                if obj.status == Article.Status.PUBLISHED:
                    if not old_obj.published_at:
                        obj.published_at = now

                    obj.rejection_reason = ""

                elif old_obj.status == Article.Status.PUBLISHED:
                    obj.published_at = None

        super().save_model(request, obj, form, change)
