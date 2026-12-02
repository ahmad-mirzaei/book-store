from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, OTPCode, OTPRequestLock
# Register your models here.


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    # ستون‌های قابل مشاهده در فهرست کاربران
    list_display = (
        "full_name",
        "phone",
        "is_staff",
        "is_active",
    )

    # امکان جست‌وجوی کاربران
    search_fields = ("phone", "full_name")

    # فیلترهای فهرست کاربران
    list_filter = ("is_staff", "is_active", "is_superuser")

    # فیلدهای قابل ویرایش در صفحه کاربر
    fieldsets = (
        ("اطلاعات حساب", {
            "fields": ("phone", "password")
        }),
        ("اطلاعات شخصی", {
            "fields": ("full_name",)
        }),
        ("دسترسی‌ها", {
            "fields": (
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),
        ("اطلاعات زمانی", {
            "fields": ("last_login", "date_joined")
        }),
    )

    # فیلدهای ساخت کاربر جدید
    add_fieldsets = (
        ("ایجاد کاربر", {
            "classes": ("wide",),
            "fields": ("phone", "password1", "password2", "is_staff", "is_superuser"),
        }),
    )

    ordering = ("phone",)
    readonly_fields = ("date_joined", "last_login")


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display = ("phone", "created_at", "expires_at", "attempts", "is_used")
    search_fields = ("phone",)
    list_filter = ("is_used",)


@admin.register(OTPRequestLock)
class OTPRequestLockAdmin(admin.ModelAdmin):
    list_display = ("phone",)
    search_fields = ("phone",)
