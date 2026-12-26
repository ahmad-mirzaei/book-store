
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
import jdatetime
from django.utils import timezone
from django.utils.html import format_html

from unfold.admin import ModelAdmin

from .models import User, OTPCode, OTPRequestLock


# ==================================================
# تنظیمات ظاهری
# ==================================================

COLORS = {
    "success": ("#DCFCE7", "#166534"),
    "warning": ("#FFF4D6", "#9A6700"),
    "danger": ("#FEE2E2", "#991B1B"),
    "neutral": ("#F1F5F9", "#475569"),
    "gold": ("#F8F3E9", "#A17D37"),
}


def status_badge(label, background, color):
    return format_html(
        '<span style="display:inline-flex;'
        'align-items:center;justify-content:center;'
        'padding:5px 11px;border-radius:20px;'
        'background:{};color:{};font-size:11px;'
        'font-weight:700;white-space:nowrap;">{}</span>',
        background,
        color,
        label,
    )


# ==================================================
# مدیریت کاربران
# ==================================================

@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):

    list_display = (
        "profile_preview",
        "full_name",
        "phone",
        "account_status",
        "staff_status",
        "date_joined",
    )

    list_display_links = (
        "profile_preview",
        "full_name",
        "phone",
    )

    search_fields = (
        "phone",
        "full_name",
    )

    list_filter = (
        "is_active",
        "is_staff",
        "is_superuser",
        "date_joined",
    )

    ordering = (
        "-date_joined",
    )

    list_per_page = 25

    readonly_fields = (
        "profile_preview",
        "date_joined",
        "last_login",
    )

    filter_horizontal = (
        "groups",
        "user_permissions",
    )

    fieldsets = (
        (
            "اطلاعات حساب",
            {
                "fields": (
                    "phone",
                    "password",
                )
            },
        ),
        (
            "اطلاعات شخصی",
            {
                "fields": (
                    "profile_image",
                    "profile_preview",
                    "full_name",
                )
            },
        ),
        (
            "اطلاعات تماس و نشانی",
            {
                "fields": (
                    "province",
                    "city",
                    "address",
                    "postal_code",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "وضعیت و دسترسی‌ها",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (
            "اطلاعات زمانی",
            {
                "fields": (
                    "last_login",
                    "date_joined",
                )
            },
        ),
    )

    add_fieldsets = (
        (
            "ایجاد حساب کاربری",
            {
                "classes": ("wide",),
                "fields": (
                    "phone",
                    "full_name",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
    )

    save_on_top = True

    # ----------------------------------------------
    # تصویر پروفایل
    # ----------------------------------------------

    @admin.display(description="تصویر")
    def profile_preview(self, obj):

        if obj and obj.profile_image:
            return format_html(
                '<img src="{}" style="width:38px;height:38px;'
                'object-fit:cover;border-radius:50%;'
                'border:1px solid #E5E7EB;" />',
                obj.profile_image.url,
            )

        return format_html(
            '<span style="display:inline-flex;width:38px;height:38px;'
            'align-items:center;justify-content:center;'
            'border-radius:50%;background:#F8F3E9;'
            'color:#B99550;font-weight:800;">'
            '{}'
            '</span>',
            (obj.full_name or "?")[:1],
        )

    # ----------------------------------------------
    # وضعیت حساب
    # ----------------------------------------------

    @admin.display(description="وضعیت حساب", ordering="is_active")
    def account_status(self, obj):

        if obj.is_active:
            return status_badge("فعال", *COLORS["success"])

        return status_badge("غیرفعال", *COLORS["danger"])

    # ----------------------------------------------
    # سطح دسترسی
    # ----------------------------------------------

    @admin.display(description="سطح دسترسی", ordering="is_staff")
    def staff_status(self, obj):

        if obj.is_superuser:
            return status_badge("مدیر کل", *COLORS["gold"])

        if obj.is_staff:
            return status_badge("مدیر", *COLORS["warning"])

        return status_badge("کاربر عادی", *COLORS["neutral"])


# ==================================================
# مدیریت کدهای یک‌بارمصرف
# ==================================================

@admin.register(OTPCode)
class OTPCodeAdmin(ModelAdmin):

    list_display = (
        "phone",
        "created_at",
        "expires_at",
        "attempts",
        "otp_status",
        "expiry_status",
    )

    list_display_links = (
        "phone",
    )

    search_fields = (
        "phone",
    )

    list_filter = (
        "is_used",
        "created_at",
        "expires_at",
    )

    ordering = (
        "-created_at",
    )

    list_per_page = 30

    date_hierarchy = "created_at"

    # ----------------------------------------------
    # وضعیت استفاده
    # ----------------------------------------------

    @admin.display(description="وضعیت کد")
    def otp_status(self, obj):

        if obj.is_used:
            return status_badge("استفاده شده", *COLORS["neutral"])

        return status_badge("استفاده نشده", *COLORS["success"])

    # ----------------------------------------------
    # وضعیت انقضا
    # ----------------------------------------------

    @admin.display(description="اعتبار کد")
    def expiry_status(self, obj):

        if obj.expires_at <= timezone.now():
            return status_badge("منقضی شده", *COLORS["danger"])

        if obj.is_used:
            return status_badge("مصرف شده", *COLORS["neutral"])

        return status_badge("معتبر", *COLORS["success"])


# ==================================================
# مدیریت محدودیت درخواست کد
# ==================================================

@admin.register(OTPRequestLock)
class OTPRequestLockAdmin(ModelAdmin):

    list_display = (
        "phone",
    )

    list_display_links = (
        "phone",
    )

    search_fields = (
        "phone",
    )

    ordering = (
        "phone",
    )

    list_per_page = 30


# =========================================
# هماهنگ کردن صفحه‌های گروه‌ها و Axes با Unfold
# =========================================
from django.contrib import admin as django_admin
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.models import Group
from axes.admin import AccessAttemptAdmin, AccessFailureLogAdmin, AccessLogAdmin
from axes.models import AccessAttempt, AccessFailureLog, AccessLog
from unfold.admin import ModelAdmin as UnfoldModelAdmin

for model, base in (
    (Group, BaseGroupAdmin),
    (AccessAttempt, AccessAttemptAdmin),
    (AccessLog, AccessLogAdmin),
    (AccessFailureLog, AccessFailureLogAdmin),
):
    if django_admin.site.is_registered(model):
        django_admin.site.unregister(model)
        django_admin.site.register(model, type(base.__name__, (base, UnfoldModelAdmin), {}))


# =========================================
# دسترسی ساده با «نقش»
# =========================================
from django import forms
from unfold.widgets import UnfoldAdminCheckboxSelectMultipleWidget

ACCESS_FIELDS = ("is_staff", "is_superuser", "groups", "user_permissions")


class RoleField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, group):
        return "پشتیبانی تیکت‌ها" if group.name == "Support" else group.name


class RoleUserAdmin(UserAdmin):
    filter_horizontal = ("user_permissions",)
    list_filter = ("groups", "is_active", "is_staff", "is_superuser", "date_joined")

    fieldsets = tuple(
        item for item in UserAdmin.fieldsets if item[0] != "وضعیت و دسترسی‌ها"
    )[:3] + (
        ("دسترسی ادمین", {
            "description": "فقط نقش‌های این کاربر را تیک بزنید.",
            "fields": ("is_active", "groups", "is_superuser"),
        }),
        ("تنظیمات پیشرفته", {
            "classes": ("collapse",),
            "fields": ("is_staff", "user_permissions"),
        }),
        UserAdmin.fieldsets[-1],
    )
    add_fieldsets = (
        ("ایجاد حساب کاربری", {
            "classes": ("wide",),
            "fields": ("phone", "full_name", "password1", "password2", "groups", "is_superuser"),
        }),
    )

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "groups":
            return RoleField(
                queryset=db_field.related_model.objects.order_by("name"),
                widget=UnfoldAdminCheckboxSelectMultipleWidget,
                required=False,
                label="نقش‌ها",
            )
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        user = form.instance
        # داشتن نقش یعنی اجازه‌ی ورود به پنل
        if not user.is_staff and (user.is_superuser or user.groups.exists()):
            user.is_staff = True
            user.save(update_fields=["is_staff"])

    # فقط مدیر کل می‌تواند دسترسی‌ها را تغییر دهد
    def get_readonly_fields(self, request, obj=None):
        fields = tuple(super().get_readonly_fields(request, obj))
        return fields if request.user.is_superuser else fields + ACCESS_FIELDS

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj is None and not request.user.is_superuser:
            return ((fieldsets[0][0], {"fields": ("phone", "full_name", "password1", "password2")}),)
        return fieldsets

    def has_change_permission(self, request, obj=None):
        if obj and obj.is_superuser and not request.user.is_superuser:
            return False
        return super().has_change_permission(request, obj)


django_admin.site.unregister(User)
django_admin.site.register(User, RoleUserAdmin)


# =========================================
# دسترسی‌های جزئی با عنوان فارسی
# =========================================
SECTIONS = {
    "accounts": "کاربران", "books": "کتاب‌ها", "orders": "سفارش‌ها",
    "payments": "پرداخت‌ها", "forum": "انجمن", "blog": "وبلاگ",
    "exercises": "تمرین‌ها", "support": "پشتیبانی",
}
ACTIONS = {"view": "دیدن", "add": "افزودن", "change": "ویرایش", "delete": "حذف"}


class PermissionField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, perm):
        section = SECTIONS.get(perm.content_type.app_label, perm.content_type.app_label)
        model = perm.content_type.model_class()
        name = model._meta.verbose_name if model else perm.content_type.model
        action = ACTIONS.get(perm.codename.split("_")[0])
        return f"{section} ← {name}: {action}" if action else f"{section} ← {perm.name}"


class FriendlyUserAdmin(RoleUserAdmin):
    filter_horizontal = ()

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "user_permissions":
            return PermissionField(
                queryset=db_field.related_model.objects.filter(
                    content_type__app_label__in=SECTIONS
                ).select_related("content_type").order_by(
                    "content_type__app_label", "content_type__model", "id"
                ),
                widget=UnfoldAdminCheckboxSelectMultipleWidget,
                required=False,
                label="دسترسی‌های جزئی",
                help_text="فقط وقتی نقش‌ها کافی نیستند چیزی را اینجا تیک بزنید.",
            )
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "is_staff" and field:
            field.label = "اجازه‌ی ورود به پنل"
            field.help_text = "با انتخاب نقش خودکار روشن می‌شود."
        return field

    def save_related(self, request, form, formsets, change):
        # دسترسی‌هایی که در فرم نمایش داده نمی‌شوند نباید هنگام ذخیره پاک شوند
        hidden = list(
            form.instance.user_permissions.exclude(content_type__app_label__in=SECTIONS)
        )
        super().save_related(request, form, formsets, change)
        if hidden:
            form.instance.user_permissions.add(*hidden)


django_admin.site.unregister(User)
django_admin.site.register(User, FriendlyUserAdmin)


# =========================================
# برچسب‌های فارسی صفحه‌ی کاربر
# =========================================
@admin.display(description="تاریخ عضویت")
def joined_at(self, obj):
    return jdatetime.datetime.fromgregorian(
        datetime=timezone.localtime(obj.date_joined)
    ).strftime("%Y/%m/%d - %H:%M")


class UserPageAdmin(FriendlyUserAdmin):
    readonly_fields = ("profile_preview", "joined_at", "last_login")
    joined_at = joined_at
    fieldsets = FriendlyUserAdmin.fieldsets[:-1] + (
        ("اطلاعات زمانی", {"fields": ("last_login", "joined_at")}),
    )

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field and db_field.name == "is_active":
            field.label = "حساب فعال است"
        if field and db_field.name == "groups":
            # حذف دکمه‌ی سه‌نقطه‌ی کنار نقش‌ها
            field.widget = getattr(field.widget, "widget", field.widget)
        return field


django_admin.site.unregister(User)
django_admin.site.register(User, UserPageAdmin)
