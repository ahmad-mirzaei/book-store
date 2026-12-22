
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.core.exceptions import ValidationError

from django.db import transaction
from django.db.models import Max, Q

class ExerciseCategory(models.Model):

    LEVEL_CHOICES = [
        ('beginner', 'مقدماتی'),
        ('intermediate', 'متوسط'),
        ('advanced', 'پیشرفته'),
    ]

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='نام سطح'
    )

    slug = models.SlugField(
        max_length=120,
        unique=True,
        verbose_name='نامک'
    )

    level = models.CharField(
        max_length=20,
        choices=LEVEL_CHOICES,
        unique=True,
        verbose_name='سطح تمرین'
    )

    description = models.TextField(
        blank=True,
        verbose_name='توضیحات'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='فعال'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    class Meta:
        verbose_name = 'دسته‌بندی تمرین'
        verbose_name_plural = 'دسته‌بندی تمرین‌ها'
        ordering = ['level']

    def __str__(self):
        return self.name


class ExerciseTopic(models.Model):

    name = models.CharField(
        max_length=150,
        unique=True,
        verbose_name='نام مبحث'
    )

    slug = models.SlugField(
        max_length=170,
        unique=True,
        blank=True,
        verbose_name='نامک'
    )

    description = models.TextField(
        blank=True,
        verbose_name='توضیحات مبحث'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='فعال'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    class Meta:
        verbose_name = 'مبحث پایتون'
        verbose_name_plural = 'مباحث پایتون'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Exercise(models.Model):

    category = models.ForeignKey(
        ExerciseCategory,
        on_delete=models.PROTECT,
        related_name='exercises',
        verbose_name='سطح تمرین'
    )

    topic = models.ForeignKey(
        ExerciseTopic,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exercises',
        verbose_name='مبحث پایتون'
    )

    number = models.PositiveIntegerField(
        editable=False,
        verbose_name='شماره تمرین'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='عنوان تمرین'
    )

    slug = models.SlugField(
        max_length=220,
        unique=True,
        blank=True,
        verbose_name='نامک'
    )

    statement = models.TextField(
        verbose_name='صورت مسئله'
    )

    sample_input = models.TextField(
        blank=True,
        verbose_name='ورودی نمونه'
    )

    sample_output = models.TextField(
        blank=True,
        verbose_name='خروجی نمونه'
    )

    explanation = models.TextField(
        blank=True,
        verbose_name='توضیح نمونه'
    )

    points = models.PositiveIntegerField(
        default=10,
        verbose_name='امتیاز حل تمرین'
    )

    is_published = models.BooleanField(
        default=False,
        verbose_name='منتشر شده'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین ویرایش'
    )

    class Meta:
        verbose_name = 'تمرین'
        verbose_name_plural = 'تمرین‌ها'
        ordering = ['-created_at', '-id']

        constraints = [
            models.UniqueConstraint(
                fields=['category', 'number'],
                condition=Q(number__isnull=False),
                name='unique_exercise_number_per_category'
            )
        ]

        indexes = [
            models.Index(
                fields=['is_published', '-created_at']
            ),
        ]

    def save(self, *args, **kwargs):

        with transaction.atomic():

            # جلوگیری از تغییر دسته‌بندی تمرین پس از ایجاد
            if not self._state.adding:
                old_category_id = Exercise.objects.only(
                    'category_id'
                ).get(pk=self.pk).category_id

                if old_category_id != self.category_id:
                    raise ValidationError(
                        'سطح تمرین پس از ایجاد قابل تغییر نیست.'
                    )

            # اختصاص شماره خودکار به تمرین جدید
            if self._state.adding:

                # قفل دسته‌بندی برای جلوگیری از شماره تکراری
                ExerciseCategory.objects.select_for_update().get(
                    pk=self.category_id
                )

                last_number = Exercise.objects.filter(
                    category_id=self.category_id
                ).aggregate(
                    max_number=Max('number')
                )['max_number'] or 0

                self.number = last_number + 1

            # ذخیره اولیه
            super().save(*args, **kwargs)

            # ساخت نامک بر اساس شناسه
            new_slug = f'exercise-{self.pk}'

            if self.slug != new_slug:
                self.slug = new_slug

                Exercise.objects.filter(
                    pk=self.pk
                ).update(slug=new_slug)



class ExerciseSubmission(models.Model):

    STATUS_CHOICES = [
        ('pending', 'در انتظار بررسی'),
        ('approved', 'تأیید شده'),
        ('rejected', 'رد شده'),
    ]

    exercise = models.ForeignKey(
        Exercise,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name='تمرین'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exercise_submissions',
        verbose_name='کاربر'
    )

    code = models.TextField(
        verbose_name='کد پاسخ'
    )

    explanation = models.TextField(
        blank=True,
        verbose_name='توضیحات کاربر'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='وضعیت بررسی'
    )

    rejection_reason = models.TextField(
        blank=True,
        verbose_name='دلیل رد پاسخ'
    )

    awarded_points = models.PositiveIntegerField(
        default=0,
        verbose_name='امتیاز کسب‌شده'
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_exercise_submissions',
        verbose_name='بررسی‌کننده'
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='تاریخ بررسی'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ارسال'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین ویرایش'
    )

    class Meta:
        verbose_name = 'پاسخ تمرین'
        verbose_name_plural = 'پاسخ‌های تمرین'
        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['exercise', 'user'],
                name='unique_exercise_submission_per_user'
            )
        ]

    def save(self, *args, **kwargs):

        if self.pk:
            old = ExerciseSubmission.objects.filter(
                pk=self.pk
            ).first()

            if old and old.status == 'approved':
                raise ValidationError(
                    'پاسخ تأییدشده قابل ویرایش نیست.'
                )

        elif self.status == 'approved':
            raise ValidationError(
                'ایجاد پاسخ با وضعیت تأییدشده مجاز نیست.'
            )

        if self.status == 'approved':

            if not self.reviewed_by_id or not self.reviewed_at:
                raise ValidationError(
                    'برای تأیید پاسخ، بررسی‌کننده و تاریخ بررسی الزامی است.'
                )

            if not (
                self.reviewed_by.is_staff
                or self.reviewed_by.is_superuser
            ):
                raise ValidationError(
                    'فقط مدیر می‌تواند پاسخ را تأیید کند.'
                )

            self.rejection_reason = ''

        elif self.status == 'rejected':

            if not self.rejection_reason.strip():
                raise ValidationError(
                    'برای رد پاسخ، وارد کردن دلیل الزامی است.'
                )

            if not self.reviewed_by_id or not self.reviewed_at:
                raise ValidationError(
                    'برای رد پاسخ، بررسی‌کننده و تاریخ بررسی الزامی است.'
                )

            if not (
                self.reviewed_by.is_staff
                or self.reviewed_by.is_superuser
            ):
                raise ValidationError(
                    'فقط مدیر می‌تواند پاسخ را رد کند.'
                )

            self.awarded_points = 0

        else:
            self.awarded_points = 0
            self.rejection_reason = ''

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):

        if self.status == 'approved':
            raise ValidationError(
                'حذف پاسخ تأییدشده مجاز نیست.'
            )

        return super().delete(*args, **kwargs)

    def __str__(self):
        return f'{self.user} - {self.exercise}'



class UserExerciseProgress(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exercise_progress',
        verbose_name='کاربر'
    )

    intermediate_unlocked = models.BooleanField(
        default=False,
        verbose_name='باز شدن سطح متوسط'
    )

    advanced_unlocked = models.BooleanField(
        default=False,
        verbose_name='باز شدن سطح پیشرفته'
    )

    final_reward_unlocked = models.BooleanField(
        default=False,
        verbose_name='فعال شدن جایزه نهایی'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ایجاد'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین به‌روزرسانی'
    )

    class Meta:
        verbose_name = 'پیشرفت تمرین کاربر'
        verbose_name_plural = 'پیشرفت تمرین کاربران'

    def __str__(self):
        return f'پیشرفت تمرین‌های {self.user}'
