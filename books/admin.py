
from django.contrib import admin
from django.http import Http404
from django.shortcuts import render
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from unfold.admin import ModelAdmin, TabularInline

from .models import (
    Category,
    Book,
    BookImage,
    BookReview,
    BookRating,
)


# ==================================================
# تنظیمات عمومی
# ==================================================

LOW_STOCK_THRESHOLD = 5


# ==================================================
# Category Admin
# ==================================================

@admin.register(Category)
class CategoryAdmin(ModelAdmin):

    actions = ["delete_selected"]
    actions_on_top = True
    actions_on_bottom = True
    actions_selection_counter = True

    list_display = (
        "name",
        "book_count",
        "detail_link",
    )

    list_display_links = ("name",)

    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 20

    # ----------------------------------------------
    # URL صفحه جزئیات دسته‌بندی
    # ----------------------------------------------

    def get_urls(self):

        custom_urls = [
            path(
                "<path:object_id>/detail/",
                self.admin_site.admin_view(self.detail_view),
                name="books_category_detail",
            ),
        ]

        return custom_urls + super().get_urls()

    # ----------------------------------------------
    # نمایش تعداد کتاب‌ها
    # ----------------------------------------------

    @admin.display(description="تعداد کتاب‌ها")
    def book_count(self, obj):
        return obj.books.count()

    # ----------------------------------------------
    # لینک صفحه جزئیات
    # ----------------------------------------------

    @admin.display(description="جزئیات")
    def detail_link(self, obj):

        url = reverse(
            "admin:books_category_detail",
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

        books = category.books.select_related(
            "category"
        ).order_by("-created_at")

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": category,
            "title": f"جزئیات دسته‌بندی: {category.name}",
            "category": category,
            "books": books,
            "total_books": books.count(),
            "active_books": books.filter(is_active=True).count(),
            "unavailable_books": books.filter(stock__lte=0).count(),
            "change_url": reverse(
                "admin:books_category_change",
                args=[category.pk],
            ),
            "changelist_url": reverse(
                "admin:books_category_changelist",
            ),
            "has_change_permission": self.has_change_permission(
                request,
                category,
            ),
        }

        request.current_app = self.admin_site.name

        return render(
            request,
            "admin/books/category/detail.html",
            context,
        )


# ==================================================
# Book Images Inline
# ==================================================

class BookImageInline(TabularInline):

    model = BookImage
    extra = 1
    tab = True

    verbose_name = "تصویر کتاب"
    verbose_name_plural = "تصاویر تکمیلی کتاب"


# ==================================================
# Book Admin
# ==================================================

@admin.register(Book)
class BookAdmin(ModelAdmin):

    actions = ["delete_selected"]
    actions_on_top = True
    actions_on_bottom = True
    actions_selection_counter = True
    list_disable_select_all = False

    list_display = (
        "cover_preview",
        "title",
        "author",
        "category",
        "price",
        "edition",
        "weight",
        "pages",
        "stock",
        "stock_status",
        "is_active",
        "created_at",
        "detail_link",
    )

    list_display_links = (
        "cover_preview",
        "title",
    )

    list_filter = (
        "category",
        "is_active",
        "created_at",
    )

    search_fields = (
        "title",
        "author",
    )

    list_editable = (
        "price",
        "edition",
        "weight",
        "pages",
        "stock",
        "is_active",
    )

    readonly_fields = (
        "cover_preview",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "اطلاعات اصلی کتاب",
            {
                "fields": (
                    "title",
                    "author",
                    "category",
                    "description",
                ),
            },
        ),
        (
            "مشخصات و قیمت",
            {
                "fields": (
                    "price",
                    "weight",
                    "pages",
                    "edition",
                ),
            },
        ),
        (
            "تصویر و موجودی",
            {
                "fields": (
                    "cover",
                    "cover_preview",
                    "stock",
                    "is_active",
                ),
            },
        ),
        (
            "اطلاعات سیستمی",
            {
                "classes": ("collapse",),
                "fields": (
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    inlines = (BookImageInline,)

    list_select_related = ("category",)

    ordering = ("-created_at",)

    list_per_page = 20

    save_on_top = True

    # ----------------------------------------------
    # URL صفحه جزئیات
    # ----------------------------------------------

    def get_urls(self):

        custom_urls = [
            path(
                "<path:object_id>/detail/",
                self.admin_site.admin_view(self.detail_view),
                name="books_book_detail",
            ),
        ]

        return custom_urls + super().get_urls()

    # ----------------------------------------------
    # نمایش صفحه جزئیات
    # ----------------------------------------------

    def detail_view(self, request, object_id):

        book = self.get_object(request, object_id)

        if book is None:
            raise Http404("کتاب موردنظر پیدا نشد.")

        if not self.has_view_permission(request, book):
            raise Http404

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "original": book,
            "title": f"جزئیات کتاب: {book.title}",
            "book": book,
            "images": book.images.all(),
            "change_url": reverse(
                "admin:books_book_change",
                args=[book.pk],
            ),
            "changelist_url": reverse(
                "admin:books_book_changelist",
            ),
            "has_change_permission": self.has_change_permission(
                request,
                book,
            ),
        }

        request.current_app = self.admin_site.name

        return render(
            request,
            "admin/books/book/detail.html",
            context,
        )

    # ----------------------------------------------
    # لینک جزئیات
    # ----------------------------------------------

    @admin.display(description="جزئیات")
    def detail_link(self, obj):

        url = reverse(
            "admin:books_book_detail",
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
    # پیش نمایش جلد
    # ----------------------------------------------

    @admin.display(description="جلد کتاب")
    def cover_preview(self, obj):

        if obj and obj.cover:

            return format_html(
                '<img src="{}" '
                'style="width:48px;height:64px;'
                'object-fit:cover;border-radius:7px;'
                'border:1px solid #E5E7EB;" />',
                obj.cover.url,
            )

        return mark_safe(
            '<span style="color:#929EAC;font-size:11px;">'
            'بدون تصویر'
            '</span>'
        )

    # ----------------------------------------------
    # وضعیت موجودی
    # ----------------------------------------------

    @admin.display(description="وضعیت موجودی")
    def stock_status(self, obj):

        if obj.stock <= 0:
            label = "ناموجود"
            background = "#FEE2E2"
            color = "#991B1B"

        elif obj.stock <= LOW_STOCK_THRESHOLD:
            label = "موجودی کم"
            background = "#FFF4D6"
            color = "#9A6700"

        else:
            label = "موجود"
            background = "#DCFCE7"
            color = "#166534"

        return format_html(
            '<span style="background:{};color:{};'
            'padding:5px 11px;border-radius:20px;'
            'font-size:11px;font-weight:700;'
            'white-space:nowrap;">{}</span>',
            background,
            color,
            label,
        )

    # ----------------------------------------------
    # وضعیت انتشار
    # ----------------------------------------------

    @admin.display(description="وضعیت انتشار")
    def publication_status(self, obj):

        if obj.is_active:
            label = "منتشر شده"
            background = "#DCFCE7"
            color = "#166534"

        else:
            label = "پیش‌نویس"
            background = "#F1F5F9"
            color = "#475569"

        return format_html(
            '<span style="background:{};color:{};'
            'padding:5px 11px;border-radius:20px;'
            'font-size:11px;font-weight:700;">{}</span>',
            background,
            color,
            label,
        )


# ==================================================
# Book Review Admin
# ==================================================

@admin.register(BookReview)
class BookReviewAdmin(ModelAdmin):

    actions = ["delete_selected"]
    actions_on_top = True
    actions_on_bottom = True
    actions_selection_counter = True

    list_display = (
        "id",
        "book",
        "user",
        "parent_display",
        "message_preview",
        "is_approved",
        "created_at",
    )

    list_display_links = ("id", "book")

    list_filter = (
        "is_approved",
        "created_at",
        "book",
    )

    search_fields = (
        "book__title",
        "user__phone",
        "user__full_name",
        "comment",
    )

    list_editable = ("is_approved",)

    readonly_fields = ("created_at",)

    list_select_related = (
        "book",
        "user",
        "parent",
    )

    date_hierarchy = "created_at"

    ordering = ("-created_at",)

    list_per_page = 30

    save_on_top = True

    @admin.display(description="نوع پیام")
    def parent_display(self, obj):

        if obj.parent_id:
            return f"پاسخ به پیام شماره {obj.parent_id}"

        return "نظر یا پرسش اصلی"

    @admin.display(description="متن پیام")
    def message_preview(self, obj):

        content = obj.comment or ""

        if len(content) > 60:
            content = content[:60] + "..."

        return content


# ==================================================
# Book Rating Admin
# ==================================================

@admin.register(BookRating)
class BookRatingAdmin(ModelAdmin):

    actions = ["delete_selected"]
    actions_on_top = True
    actions_on_bottom = True
    actions_selection_counter = True

    list_display = (
        "book",
        "user",
        "rating_display",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "rating",
        "created_at",
    )

    search_fields = (
        "book__title",
        "user__phone",
        "user__full_name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "book",
        "user",
    )

    ordering = ("-created_at",)

    list_per_page = 30

    @admin.display(description="امتیاز")
    def rating_display(self, obj):

        stars = "★" * obj.rating

        return format_html(
            '<span style="color:#B99550;'
            'font-size:15px;font-weight:800;">'
            '{}'
            '</span>',
            stars,
        )


# =========================================
# فیلتر موجودی و عملیات گروهی کتاب‌ها
# =========================================
from django.contrib import admin, messages
from django.utils import timezone


class StockFilter(admin.SimpleListFilter):
    title = "وضعیت موجودی"
    parameter_name = "stock_level"

    def lookups(self, request, model_admin):
        return (("out", "ناموجود"), ("low", "رو به اتمام (۵ یا کمتر)"), ("ok", "موجود"))

    def queryset(self, request, queryset):
        rules = {"out": {"stock": 0}, "low": {"stock__gt": 0, "stock__lte": 5}, "ok": {"stock__gt": 5}}
        rule = rules.get(self.value())
        return queryset.filter(**rule) if rule else queryset


def _set_active(modeladmin, request, queryset, value):
    count = queryset.update(is_active=value, updated_at=timezone.now())
    modeladmin.message_user(request, f"{count} کتاب به‌روزرسانی شد.", messages.SUCCESS)


@admin.action(description="فعال کردن کتاب‌ها", permissions=["change"])
def activate_books(modeladmin, request, queryset):
    _set_active(modeladmin, request, queryset, True)


@admin.action(description="غیرفعال کردن کتاب‌ها", permissions=["change"])
def deactivate_books(modeladmin, request, queryset):
    _set_active(modeladmin, request, queryset, False)


BookAdmin.actions = (activate_books, deactivate_books, "delete_selected")
BookAdmin.list_filter = (StockFilter, "category", "is_active", "created_at")
BookAdmin.search_fields = ("title", "author", "category__name")
