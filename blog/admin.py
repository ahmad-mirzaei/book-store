
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from unfold.admin import ModelAdmin

from notifications.services import create_notification

from .models import Article, BlogCategory


def notify_author(article):
    """اطلاع نتیجه‌ی بررسی به نویسنده"""
    if article.status == Article.Status.PUBLISHED:
        title = "مقاله‌ی شما منتشر شد"
        message = f"مقاله‌ی «{article.title}» تأیید و منتشر شد."
        kind = "article_approved"
        url = reverse("blog:article_detail", args=[article.slug])
    elif article.status == Article.Status.REJECTED:
        title = "مقاله‌ی شما تأیید نشد"
        message = f"مقاله‌ی «{article.title}» تأیید نشد. {article.rejection_reason}"
        kind = "article_rejected"
        url = reverse("blog:my_articles")
    else:
        return

    create_notification(
        recipient=article.author,
        title=title,
        message=message,
        notification_type=kind,
        target_url=url,
    )


@admin.register(BlogCategory)
class BlogCategoryAdmin(ModelAdmin):
    list_display = ("title", "slug", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}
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
    prepopulated_fields = {"slug": ("title_en",)}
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
                "title_en",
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

            notify_author(article)
            updated += 1

        self.message_user(
            request,
            f"{updated} مقاله با موفقیت منتشر شد."
        )

    def save_model(self, request, obj, form, change):
        now = timezone.now()
        old_status = None

        if change:
            old_status = Article.objects.values_list("status", flat=True).get(pk=obj.pk)
        else:
            # نویسنده در فرم فقط‌خواندنی است
            obj.author = request.user

        changed = obj.status != old_status

        if changed:
            obj.reviewed_by = request.user
            obj.reviewed_at = now

            if obj.status == Article.Status.PUBLISHED:
                obj.published_at = obj.published_at or now
                obj.rejection_reason = ""
            elif old_status == Article.Status.PUBLISHED:
                obj.published_at = None

        super().save_model(request, obj, form, change)

        if changed and change and obj.author_id != request.user.pk:
            notify_author(obj)
