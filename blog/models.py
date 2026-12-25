from django.core.validators import MaxValueValidator, MinValueValidator

from django.conf import settings
from django.db import models


class BlogCategory(models.Model):
    title = models.CharField(max_length=100, verbose_name="عنوان دسته‌بندی")
    slug = models.SlugField(
        max_length=150,
        unique=True,
        allow_unicode=True,
        verbose_name="نامک"
    )
    description = models.TextField(
        blank=True,
        verbose_name="توضیحات"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال"
    )

    class Meta:
        verbose_name = "دسته‌بندی مقاله"
        verbose_name_plural = "دسته‌بندی مقالات"
        ordering = ["title"]

    def __str__(self):
        return self.title


class Article(models.Model):

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PENDING = "pending", "در انتظار تأیید"
        PUBLISHED = "published", "منتشرشده"
        REJECTED = "rejected", "ردشده"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blog_articles",
        verbose_name="نویسنده"
    )

    category = models.ForeignKey(
        BlogCategory,
        on_delete=models.PROTECT,
        related_name="articles",
        verbose_name="دسته‌بندی"
    )

    title = models.CharField(
        max_length=250,
        verbose_name="عنوان مقاله"
    )
    
    title_en = models.CharField(
        max_length=250,
        verbose_name="عنوان انگلیسی مقاله"
    )

    slug = models.SlugField(
        max_length=250,
        unique=True,
        allow_unicode=True,
        verbose_name="نامک"
    )

    excerpt = models.TextField(
        max_length=500,
        verbose_name="خلاصه مقاله"
    )

    content = models.TextField(verbose_name="متن مقاله")

    cover = models.ImageField(
        upload_to="blog/covers/",
        blank=True,
        null=True,
        verbose_name="تصویر شاخص"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
        verbose_name="وضعیت"
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="reviewed_articles",
        verbose_name="بررسی‌کننده"
    )

    rejection_reason = models.TextField(
        blank=True,
        verbose_name="دلیل رد مقاله"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین ویرایش"
    )

    submitted_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="تاریخ ارسال برای بررسی"
    )

    reviewed_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="تاریخ بررسی"
    )

    published_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="تاریخ انتشار"
    )

    views = models.PositiveIntegerField(
        default=0,
        verbose_name="تعداد بازدید"
    )

    class Meta:
        verbose_name = "مقاله"
        verbose_name_plural = "مقالات"
        ordering = ["-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "published_at"]),
        ]

    def __str__(self):
        return self.title


class ArticleRating(models.Model):
    """امتیاز ۱ تا ۵ هر کاربر به هر مقاله"""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="ratings",
        verbose_name="مقاله"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="article_ratings",
        verbose_name="کاربر"
    )

    value = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="امتیاز"
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "امتیاز مقاله"
        verbose_name_plural = "امتیازهای مقاله"
        constraints = [
            models.UniqueConstraint(
                fields=["article", "user"],
                name="unique_article_rating",
            ),
        ]
