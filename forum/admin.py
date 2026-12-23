
from django.contrib import admin, messages
from django.db import transaction
from django.db.models import Count
from django.utils.html import format_html
from django.http import Http404
from django.shortcuts import render
from django.urls import path, reverse
from unfold.admin import ModelAdmin
from .models import Category, Topic, Post, Vote, Notification
from notifications.services import (
    create_notification as create_site_notification,
)


# ==================================================
# ابزارهای مشترک
# ==================================================

COLORS = {
    "success": ("#DCFCE7", "#166534"),
    "warning": ("#FEF3C7", "#92400E"),
    "danger": ("#FEE2E2", "#991B1B"),
    "info": ("#DBEAFE", "#1E40AF"),
    "neutral": ("#F1F5F9", "#475569"),
    "gold": ("#FEF3C7", "#854D0E"),
}


def status_badge(text, color="neutral"):
    background, foreground = COLORS[color]

    return format_html(
        '<span style="display:inline-block; padding:4px 9px; '
        'border-radius:6px; background:{}; color:{}; '
        'font-size:11px; font-weight:600; white-space:nowrap;">'
        '{}</span>',
        background,
        foreground,
        text,
    )


def text_preview(value, limit=65):
    if not value:
        return "—"

    value = " ".join(value.split())

    if len(value) > limit:
        value = value[:limit] + "..."

    return value


# ==================================================
# توابع ایجاد اعلان مرکزی
# ==================================================

def notify_topic_approved(topic):
    create_site_notification(
        recipient=topic.author,
        title="پرسش شما تأیید شد",
        message=f"پرسش «{topic.title}» توسط مدیریت تأیید شد.",
        notification_type="forum_topic_approved",
        target_url=reverse(
            "forum:topic_detail",
            kwargs={"slug": topic.slug},
        ),
    )


def notify_post_approved(post):
    topic = post.topic
    target_url = reverse(
        "forum:topic_detail",
        kwargs={"slug": topic.slug},
    )

    create_site_notification(
        recipient=post.author,
        title="پاسخ شما تأیید شد",
        message=(
            f"پاسخ شما در موضوع «{topic.title}» "
            "توسط مدیریت تأیید شد."
        ),
        notification_type="forum_post_approved",
        target_url=target_url,
    )

    # صاحب سؤال هم از پاسخ جدید باخبر شود
    if topic.author_id != post.author_id:
        create_site_notification(
            recipient=topic.author,
            title="پاسخ جدید برای سؤال شما",
            message=f"برای سؤال «{topic.title}» پاسخ جدیدی ثبت شد.",
            notification_type="forum_new_reply",
            target_url=target_url,
        )


# ==================================================
# دسته‌بندی‌ها
# ==================================================


@admin.register(Category)
class CategoryAdmin(ModelAdmin):

    list_display = (
        "name",
        "slug",
        "topic_count",
        "active_status",
        "created_at",
        "detail_link",
    )

    list_display_links = ("name",)

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "slug",
        "description",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }

    ordering = ("name",)
    list_per_page = 20

    # ----------------------------------------------
    # URL صفحه جزئیات
    # ----------------------------------------------

    def get_urls(self):

        custom_urls = [
            path(
                "<path:object_id>/detail/",
                self.admin_site.admin_view(self.detail_view),
                name="forum_category_detail",
            ),
        ]

        return custom_urls + super().get_urls()

    # ----------------------------------------------
    # تعداد پرسش‌ها
    # ----------------------------------------------

    @admin.display(description="تعداد پرسش‌ها")
    def topic_count(self, obj):
        return obj.topics.count()

    # ----------------------------------------------
    # وضعیت دسته‌بندی
    # ----------------------------------------------

    @admin.display(description="وضعیت")
    def active_status(self, obj):

        if obj.is_active:
            return status_badge("فعال", "success")

        return status_badge("غیرفعال", "danger")

    # ----------------------------------------------
    # لینک جزئیات
    # ----------------------------------------------

    @admin.display(description="جزئیات")
    def detail_link(self, obj):

        url = reverse(
            "admin:forum_category_detail",
            args=[obj.pk],
        )

        return format_html(
            '<a href="{}" class="book-detail-link">'
            '<span class="material-symbols-outlined">visibility</span>'
            '<span>مشاهده</span>'
            '</a>',
            url,
        )

    # ----------------------------------------------
    # صفحه جزئیات دسته‌بندی
    # ----------------------------------------------

    def detail_view(self, request, object_id):

        category = self.get_object(request, object_id)

        if category is None:
            raise Http404("دسته‌بندی موردنظر پیدا نشد.")

        if not self.has_view_permission(request, category):
            raise Http404

        topics = category.topics.select_related(
            "author",
        ).annotate(
            _post_count=Count("posts"),
        ).order_by("-created_at")

        context = {
            **self.admin_site.each_context(request),

            "opts": self.model._meta,
            "original": category,
            "title": f"جزئیات دسته‌بندی: {category.name}",

            "category": category,
            "topics": topics,

            "total_topics": topics.count(),
            "approved_topics": topics.filter(
                is_approved=True
            ).count(),
            "solved_topics": topics.filter(
                is_solved=True
            ).count(),

            "change_url": reverse(
                "admin:forum_category_change",
                args=[category.pk],
            ),

            "changelist_url": reverse(
                "admin:forum_category_changelist",
            ),

            "has_change_permission": self.has_change_permission(
                request,
                category,
            ),
        }

        request.current_app = self.admin_site.name

        return render(
            request,
            "admin/forum/category/category_detail.html",
            context,
        )


# ==================================================
# پرسش‌ها
# ==================================================

@admin.register(Topic)
class TopicAdmin(ModelAdmin):

    actions = (
        "approve_topics",
        "reject_topics",
        "mark_as_solved",
        "reopen_topics",
        "close_topics",
        "reopen_closed_topics",
    )

    list_display = (
        "title",
        "category",
        "author",
        "post_count",
        "detail_link",
        "approval_status",
        "solution_status",
        "closed_status",
        "score",
        "created_at",
    )

    list_display_links = ("title",)

    list_filter = (
        "is_approved",
        "category",
        "is_solved",
        "is_closed",
        "created_at",
    )

    search_fields = (
        "title",
        "content",
        "author__phone",
        "author__full_name",
    )

    prepopulated_fields = {
        "slug": ("title",),
    }

    list_select_related = (
        "category",
        "author",
    )

    ordering = ("-created_at",)
    list_per_page = 25
    date_hierarchy = "created_at"
    save_on_top = True

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        return queryset.annotate(
            _post_count=Count("posts")
        )

    def save_model(self, request, obj, form, change):
        was_approved = False

        if change:
            was_approved = Topic.objects.filter(
                pk=obj.pk,
                is_approved=True,
            ).exists()

        with transaction.atomic():
            super().save_model(request, obj, form, change)

            if obj.is_approved and not was_approved:
                notify_topic_approved(obj)

    @admin.display(description="تعداد پاسخ‌ها", ordering="_post_count")
    def post_count(self, obj):
        return obj._post_count

    @admin.display(description="تأیید")
    def approval_status(self, obj):
        if obj.is_approved:
            return status_badge("تأیید شده", "success")

        return status_badge("در انتظار تأیید", "warning")

    @admin.display(description="وضعیت حل")
    def solution_status(self, obj):
        if obj.is_solved:
            return status_badge("حل شده", "success")

        return status_badge("حل نشده", "neutral")

    @admin.display(description="وضعیت موضوع")
    def closed_status(self, obj):
        if obj.is_closed:
            return status_badge("بسته", "danger")

        return status_badge("باز", "info")

    @admin.action(description="تأیید پرسش‌های انتخاب‌شده")
    def approve_topics(self, request, queryset):
        with transaction.atomic():
            pending_topics = list(
                queryset.filter(is_approved=False).select_related("author")
            )

            if pending_topics:
                topic_ids = [topic.pk for topic in pending_topics]

                queryset.model.objects.filter(
                    pk__in=topic_ids
                ).update(is_approved=True)

                for topic in pending_topics:
                    notify_topic_approved(topic)

        updated = len(pending_topics)

        self.message_user(
            request,
            f"{updated} پرسش تأیید شد.",
            messages.SUCCESS,
        )

    @admin.action(description="لغو تأیید پرسش‌های انتخاب‌شده")
    def reject_topics(self, request, queryset):
        updated = queryset.update(is_approved=False)

        self.message_user(
            request,
            f"تأیید {updated} پرسش لغو شد.",
            messages.SUCCESS,
        )

    @admin.action(description="علامت‌گذاری به‌عنوان حل‌شده")
    def mark_as_solved(self, request, queryset):
        updated = queryset.update(is_solved=True)

        self.message_user(
            request,
            f"{updated} پرسش حل‌شده علامت‌گذاری شد.",
            messages.SUCCESS,
        )

    @admin.action(description="بازگرداندن وضعیت حل‌نشده")
    def reopen_topics(self, request, queryset):
        updated = queryset.update(is_solved=False)

        self.message_user(
            request,
            f"وضعیت {updated} پرسش تغییر کرد.",
            messages.SUCCESS,
        )

    @admin.action(description="بستن پرسش‌های انتخاب‌شده")
    def close_topics(self, request, queryset):
        updated = queryset.update(is_closed=True)

        self.message_user(
            request,
            f"{updated} پرسش بسته شد.",
            messages.SUCCESS,
        )

    @admin.action(description="باز کردن پرسش‌های انتخاب‌شده")
    def reopen_closed_topics(self, request, queryset):
        updated = queryset.update(is_closed=False)

        self.message_user(
            request,
            f"{updated} پرسش باز شد.",
            messages.SUCCESS,
        )


        
    # ----------------------------------------------
    # URL صفحه جزئیات پرسش
    # ----------------------------------------------

    def get_urls(self):

        custom_urls = [
            path(
                "<path:object_id>/detail/",
                self.admin_site.admin_view(self.detail_view),
                name="forum_topic_detail",
            ),
        ]

        return custom_urls + super().get_urls()


    # ----------------------------------------------
    # لینک جزئیات
    # ----------------------------------------------

    @admin.display(description="جزئیات")
    def detail_link(self, obj):

        url = reverse(
            "admin:forum_topic_detail",
            args=[obj.pk],
        )

        return format_html(
            '<a href="{}" class="book-detail-link">'
            '<span class="material-symbols-outlined">visibility</span>'
            '<span>مشاهده</span>'
            '</a>',
            url,
        )


    # ----------------------------------------------
    # صفحه جزئیات پرسش
    # ----------------------------------------------

    def detail_view(self, request, object_id):

        topic = self.get_object(request, object_id)

        if topic is None:
            raise Http404("پرسش موردنظر پیدا نشد.")

        if not self.has_view_permission(request, topic):
            raise Http404

        posts = topic.posts.select_related(
            "author",
        ).order_by("created_at")

        context = {
            **self.admin_site.each_context(request),

            "opts": self.model._meta,
            "original": topic,
            "title": f"جزئیات پرسش: {topic.title}",

            "topic": topic,
            "posts": posts,

            "total_posts": posts.count(),
            "approved_posts": posts.filter(
                is_approved=True
            ).count(),
            "accepted_posts": posts.filter(
                is_accepted=True
            ).count(),

            "change_url": reverse(
                "admin:forum_topic_change",
                args=[topic.pk],
            ),

            "changelist_url": reverse(
                "admin:forum_topic_changelist",
            ),

            "has_change_permission": self.has_change_permission(
                request,
                topic,
            ),
        }

        request.current_app = self.admin_site.name

        return render(
            request,
            "admin/forum/topic/topic_detail.html",
            context,
        )



# ==================================================
# پاسخ‌ها
# ==================================================

@admin.register(Post)
class PostAdmin(ModelAdmin):

    actions = (
        "approve_posts",
        "reject_posts",
    )

    list_display = (
        "id",
        "topic",
        "author",
        "content_preview",
        "approval_status",
        "accepted_status",
        "score",
        "created_at",
    )

    list_display_links = (
        "id",
        "topic",
    )

    list_filter = (
        "is_approved",
        "is_accepted",
        "created_at",
    )

    search_fields = (
        "content",
        "code",
        "author__phone",
        "author__full_name",
        "topic__title",
    )

    list_select_related = (
        "topic",
        "author",
    )

    ordering = ("-created_at",)
    list_per_page = 25
    date_hierarchy = "created_at"
    save_on_top = True

    def save_model(self, request, obj, form, change):
        was_approved = False

        if change:
            was_approved = Post.objects.filter(
                pk=obj.pk,
                is_approved=True,
            ).exists()

        with transaction.atomic():
            super().save_model(request, obj, form, change)

            if obj.is_approved and not was_approved:
                notify_post_approved(obj)

    @admin.display(description="متن پاسخ")
    def content_preview(self, obj):
        return text_preview(obj.content or obj.code)

    @admin.display(description="تأیید")
    def approval_status(self, obj):
        if obj.is_approved:
            return status_badge("تأیید شده", "success")

        return status_badge("در انتظار تأیید", "warning")

    @admin.display(description="پاسخ منتخب")
    def accepted_status(self, obj):
        if obj.is_accepted:
            return status_badge("پذیرفته شده", "success")

        return status_badge("عادی", "neutral")

    @admin.action(description="تأیید پاسخ‌های انتخاب‌شده")
    def approve_posts(self, request, queryset):
        with transaction.atomic():
            pending_posts = list(
                queryset.filter(is_approved=False).select_related(
                    "author",
                    "topic",
                )
            )

            if pending_posts:
                post_ids = [post.pk for post in pending_posts]

                queryset.model.objects.filter(
                    pk__in=post_ids
                ).update(is_approved=True)

                for post in pending_posts:
                    notify_post_approved(post)

        updated = len(pending_posts)

        self.message_user(
            request,
            f"{updated} پاسخ تأیید شد.",
            messages.SUCCESS,
        )

    @admin.action(description="لغو تأیید پاسخ‌های انتخاب‌شده")
    def reject_posts(self, request, queryset):
        updated = queryset.update(is_approved=False)

        self.message_user(
            request,
            f"تأیید {updated} پاسخ لغو شد.",
            messages.SUCCESS,
        )


# ==================================================
# رأی‌ها
# ==================================================

@admin.register(Vote)
class VoteAdmin(ModelAdmin):

    list_display = (
        "user",
        "target",
        "vote_status",
        "created_at",
    )

    list_filter = (
        "value",
        "created_at",
    )

    search_fields = (
        "user__phone",
        "user__full_name",
        "topic__title",
        "post__content",
    )

    list_select_related = (
        "user",
        "topic",
        "post",
    )

    ordering = ("-created_at",)
    list_per_page = 30
    date_hierarchy = "created_at"

    @admin.display(description="موضوع یا پاسخ")
    def target(self, obj):
        if obj.topic_id:
            return f"پرسش: {obj.topic.title}"

        if obj.post_id:
            return f"پاسخ #{obj.post_id}"

        return "—"

    @admin.display(description="نوع رأی")
    def vote_status(self, obj):
        if obj.value == 1:
            return status_badge("مثبت", "success")

        if obj.value == -1:
            return status_badge("منفی", "danger")

        return status_badge("بدون رأی", "neutral")


# ==================================================
# اعلان‌های قدیمی انجمن
# ==================================================

@admin.register(Notification)
class NotificationAdmin(ModelAdmin):

    list_display = (
        "recipient",
        "actor",
        "notification_type",
        "target",
        "read_status",
        "created_at",
    )

    list_filter = (
        "notification_type",
        "is_read",
        "created_at",
    )

    search_fields = (
        "recipient__phone",
        "recipient__full_name",
        "actor__phone",
        "actor__full_name",
        "topic__title",
    )

    list_select_related = (
        "recipient",
        "actor",
        "topic",
        "post",
    )

    ordering = ("-created_at",)
    list_per_page = 30
    date_hierarchy = "created_at"

    @admin.display(description="موضوع مرتبط")
    def target(self, obj):
        if obj.topic_id:
            return obj.topic.title

        if obj.post_id:
            return f"پاسخ #{obj.post_id}"

        return "—"

    @admin.display(description="وضعیت")
    def read_status(self, obj):
        if obj.is_read:
            return status_badge("خوانده شده", "success")

        return status_badge("خوانده نشده", "warning")
