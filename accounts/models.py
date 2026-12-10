
from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    PermissionsMixin,
    BaseUserManager,
)


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError("شماره موبایل الزامی است.")

        user = self.model(phone=phone, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if not password:
            raise ValueError("مدیر کل باید رمز عبور داشته باشد.")

        return self.create_user(phone, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):

    phone = models.CharField(
        max_length=11,
        unique=True,
        verbose_name="شماره موبایل"
    )

    full_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="نام و نام خانوادگی"
    )

    profile_image = models.ImageField(
        upload_to="profile_images/",
        blank=True,
        null=True,
        verbose_name="تصویر پروفایل"
    )

    province = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="استان"
    )

    city = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="شهر"
    )

    address = models.TextField(
        blank=True,
        verbose_name="آدرس دقیق"
    )

    postal_code = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="کد پستی"
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"

    def __str__(self):
        return self.phone
    
    def save(self, *args, **kwargs):
        old_image = None

        if self.pk:
            try:
                old_image = User.objects.get(pk=self.pk).profile_image
            except User.DoesNotExist:
                pass

        super().save(*args, **kwargs)

        if old_image and old_image != self.profile_image:
            old_image.delete(save=False)


class OTPCode(models.Model):
    phone = models.CharField(
        max_length=11,
        verbose_name="شماره موبایل"
    )

    code = models.CharField(
        max_length=128,
        verbose_name="کد تأیید"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="زمان ایجاد"
    )

    expires_at = models.DateTimeField(
        verbose_name="زمان انقضا"
    )

    attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="تعداد تلاش"
    )

    is_used = models.BooleanField(
        default=False,
        verbose_name="استفاده شده"
    )

    class Meta:
        verbose_name = "کد تأیید"
        verbose_name_plural = "کدهای تأیید"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.phone} - {self.created_at}"


class OTPRequestLock(models.Model):
    phone = models.CharField(
        max_length=11,
        unique=True,
        verbose_name="شماره موبایل"
    )

    def __str__(self):
        return self.phone

    class Meta:
        verbose_name = "قفل درخواست OTP"
        verbose_name_plural = "قفل‌های درخواست OTP"
