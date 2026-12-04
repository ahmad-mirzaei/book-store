from django.contrib import admin
from .models import Category, Book, BookImage, BookReview, BookRating
from django.contrib.admin.helpers import ActionForm
from django import forms
from django.contrib.admin import ActionLocation


class PersianActionForm(ActionForm):
    action = forms.ChoiceField(label="", choices=[], required=False,)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    
class BookImageInline(admin.TabularInline):
    model = BookImage
    extra = 1


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "author",
        "category",
        "edition",
        "price",
        "weight",
        "pages",
        "stock",
        "is_active",
        "created_at",
        "updated_at",)
    list_filter = ("category", "is_active")
    search_fields = ("title", "author")
    list_editable = ("edition","price", "weight", "pages", "stock", "is_active")
    inlines = [BookImageInline]
    
    def get_action_choices(
        self,
        request,
        default_choices=None,
        action_location=ActionLocation.CHANGE_LIST
    ):
        return super().get_action_choices(
            request,
            default_choices=default_choices,
            action_location=action_location
        )


admin.site.site_header = "خوش آمدید"
admin.site.site_title = "پنل مدیریت"
admin.site.index_title = "به پنل مدیریت خوش آمدید"


@admin.register(BookReview)
class BookReviewAdmin(admin.ModelAdmin):
    list_display = (
        "book",
        "user",
        "rating",
        "is_approved",
        "created_at",
    )
    list_filter = ("is_approved", "rating", "created_at")
    search_fields = ("book__title", "user__username", "comment")
    list_editable = ("is_approved",)
    readonly_fields = ("created_at",)


@admin.register(BookRating)
class BookRatingAdmin(admin.ModelAdmin):
    list_display = ("book", "user", "rating", "created_at", "updated_at")
    list_filter = ("rating", "created_at")
    search_fields = ("book__title", "user__username")




