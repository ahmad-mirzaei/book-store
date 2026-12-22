
from django.core.exceptions import ValidationError
from django.contrib import admin
from django import forms
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from unfold.admin import ModelAdmin

from .models import (
    ExerciseCategory,
    ExerciseTopic,
    Exercise,
    ExerciseSubmission,
)

from notifications.services import create_notification


@admin.register(ExerciseCategory)
class ExerciseCategoryAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'level',
        'is_active',
    )

    list_filter = (
        'level',
        'is_active',
    )

    search_fields = (
        'name',
    )

    prepopulated_fields = {
        'slug': ('name',),
    }


@admin.register(ExerciseTopic)
class ExerciseTopicAdmin(ModelAdmin):

    list_display = (
        'name',
        'slug',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
    )

    search_fields = (
        'name',
        'description',
    )

    readonly_fields = (
        'slug',
        'created_at',
    )


@admin.register(Exercise)
class ExerciseAdmin(ModelAdmin):

    def has_add_permission(self, request):
        return True

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)

        for field_name in ('sample_input', 'sample_output'):
            if field_name in form.base_fields:
                form.base_fields[field_name].widget.attrs.update({
                    'dir': 'ltr',
                    'style': 'direction: ltr; text-align: left;',
                })

        return form

    readonly_fields = (
        'slug',
        'number',
    )

    list_display = (
        'title',
        'category',
        'topic',
        'points',
        'is_published',
        'created_at',
    )

    list_filter = (
        'category',
        'topic',
        'is_published',
    )

    search_fields = (
        'title',
        'statement',
        'topic__name',
    )

    list_editable = (
        'points',
        'is_published',
    )


class ExerciseSubmissionAdminForm(forms.ModelForm):

    class Meta:
        model = ExerciseSubmission
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()

        # جلوگیری از ویرایش پاسخ تأییدشده
        if self.instance.pk:
            current_status = (
                ExerciseSubmission.objects
                .filter(pk=self.instance.pk)
                .values_list('status', flat=True)
                .first()
            )

            if current_status == 'approved':
                raise forms.ValidationError(
                    'این پاسخ قبلاً تأیید شده است و امکان ویرایش آن وجود ندارد.'
                )

        status = cleaned_data.get('status')
        reason = cleaned_data.get('rejection_reason', '')

        # هنگام رد پاسخ، ثبت دلیل الزامی است
        if status == 'rejected' and not reason.strip():
            self.add_error(
                'rejection_reason',
                'برای رد پاسخ باید دلیل آن را بنویسید.'
            )

        return cleaned_data


@admin.register(ExerciseSubmission)
class ExerciseSubmissionAdmin(admin.ModelAdmin):

    form = ExerciseSubmissionAdminForm

    list_display = (
        'exercise',
        'user',
        'status',
        'awarded_points',
        'reviewed_by',
        'created_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        'exercise__title',
        'user__phone',
        'user__full_name',
    )

    readonly_fields = (
        'exercise',
        'user',
        'code',
        'explanation',
        'awarded_points',
        'reviewed_by',
        'reviewed_at',
        'created_at',
        'updated_at',
    )

    fields = (
        'exercise',
        'user',
        'code',
        'explanation',
        'status',
        'rejection_reason',
        'awarded_points',
        'reviewed_by',
        'reviewed_at',
        'created_at',
        'updated_at',
    )

    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        if obj and obj.status == 'approved':
            return False

        return super().has_delete_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))

        if obj and obj.status == 'approved':
            readonly.append('status')

        return readonly

    def save_model(self, request, obj, form, change):

        if not request.user.is_staff and not request.user.is_superuser:
            raise ValidationError('شما اجازه انجام این عملیات را ندارید.')

        old_status = None

        if change:
            old_obj = ExerciseSubmission.objects.get(pk=obj.pk)
            old_status = old_obj.status

        # تأیید از مسیر سرویس اختصاصی انجام می‌شود
        if change and obj.status == 'approved':

            from .services import approve_submission

            approve_submission(obj.pk, request.user)
            obj.refresh_from_db()
            return

        with transaction.atomic():

            if obj.status == 'rejected':
                obj.awarded_points = 0
                obj.reviewed_by = request.user
                obj.reviewed_at = timezone.now()

            else:
                obj.awarded_points = 0
                obj.reviewed_by = None
                obj.reviewed_at = None
                obj.rejection_reason = ''

            super().save_model(request, obj, form, change)

            # اعلان فقط هنگام تغییر واقعی به وضعیت ردشده
            if obj.status == 'rejected' and old_status != 'rejected':

                create_notification(
                    recipient=obj.user,
                    title='پاسخ تمرین شما رد شد',
                    message=(
                        f'پاسخ شما برای تمرین «{obj.exercise.title}» '
                        f'رد شد. دلیل: {obj.rejection_reason}'
                    ),
                    notification_type='exercise_rejected',
                    target_url=reverse(
                        'exercises:exercise_detail',
                        kwargs={'slug': obj.exercise.slug}
                    ),
                )
