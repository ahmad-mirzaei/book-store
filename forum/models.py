from django.db import models
from django.conf import settings

# Create your models here.

class Category(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="نام دسته‌بندی"
    )
    slug = models.SlugField(
        max_length=120,
        unique=True,
        verbose_name="نامک"
    )
    description = models.TextField(
        blank=True,
        verbose_name="توضیحات"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال بودن"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )

    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"
        ordering = ["name"]

    def __str__(self):
        return self.name



class Topic(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="topics",
        verbose_name="دسته‌بندی"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="forum_topics",
        verbose_name="نویسنده"
    )
    title = models.CharField(
        max_length=200,
        verbose_name="عنوان موضوع"
    )
    slug = models.SlugField(
        max_length=220,
        unique=True,
        verbose_name="نامک"
    )
    content = models.TextField(
        verbose_name="متن موضوع"
    )
    is_solved = models.BooleanField(
        default=False,
        verbose_name="حل‌شده"
    )
    is_closed = models.BooleanField(
        default=False,
        verbose_name="بسته‌شده"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین ویرایش"
    )

    class Meta:
        verbose_name = "موضوع"
        verbose_name_plural = "موضوعات"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Post(models.Model):
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name="posts",
        verbose_name="موضوع"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="forum_posts",
        verbose_name="نویسنده"
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name="پاسخ به"
    )
    content = models.TextField(
        verbose_name="متن پاسخ"
    )
    is_accepted = models.BooleanField(
        default=False,
        verbose_name="پاسخ پذیرفته‌شده"
    )
    is_approved = models.BooleanField(
        default=True,
        verbose_name="تأیید شده"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین ویرایش"
    )

    class Meta:
        verbose_name = "پاسخ"
        verbose_name_plural = "پاسخ‌ها"
        ordering = ["created_at"]

        constraints = [
            # هر موضوع فقط یک پاسخ اصلی پذیرفته‌شده داشته باشد
            models.UniqueConstraint(
                fields=["topic"],
                condition=models.Q(
                    is_accepted=True,
                    parent__isnull=True,
                ),
                name="unique_accepted_post_per_topic",
            ),
        ]

    def __str__(self):
        return f"پاسخ به: {self.topic.title}"


class Vote(models.Model):
    # کاربری که رأی داده است
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="forum_votes",
        verbose_name="کاربر"
    )

    # رأی مربوط به کدام پاسخ است
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="votes",
        verbose_name="پاسخ"
    )

    # مقدار ۱ برای رأی مثبت و ۱- برای رأی منفی
    value = models.SmallIntegerField(
        choices=[
            (1, "مثبت"),
            (-1, "منفی"),
        ],
        verbose_name="نوع رأی"
    )

    # زمان ثبت رأی
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت رأی"
    )

    class Meta:
        verbose_name = "رأی"
        verbose_name_plural = "رأی‌ها"

        # هر کاربر فقط یک رأی برای هر پاسخ می‌تواند داشته باشد
        constraints = [
            models.UniqueConstraint(
                fields=["user", "post"],
                name="unique_user_post_vote"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.post_id} - {self.value}"



class Notification(models.Model):
    # کاربری که اعلان را دریافت می‌کند
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="forum_notifications",
        verbose_name="دریافت‌کننده"
    )

    # کاربری که باعث ایجاد اعلان شده است
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_forum_notifications",
        verbose_name="ایجادکننده اعلان"
    )

    # نوع اتفاقی که باعث ایجاد اعلان شده است
    notification_type = models.CharField(
        max_length=50,
        choices=[
            ("new_reply", "پاسخ جدید"),
            ("reply_to_reply", "پاسخ به پاسخ"),
            ("accepted_answer", "پذیرفته شدن پاسخ"),
            ("new_vote", "رأی جدید"),
        ],
        verbose_name="نوع اعلان"
    )

    # موضوع مرتبط با اعلان
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
        verbose_name="موضوع مرتبط"
    )

    # پاسخ مرتبط با اعلان
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
        verbose_name="پاسخ مرتبط"
    )

    # وضعیت خوانده شدن اعلان
    is_read = models.BooleanField(
        default=False,
        verbose_name="خوانده شده"
    )

    # زمان ایجاد اعلان
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )

    class Meta:
        verbose_name = "اعلان"
        verbose_name_plural = "اعلان‌ها"
        ordering = ["-created_at"]

    def __str__(self):
        return f"اعلان برای {self.recipient}"



class Report(models.Model):
    # دلایل قابل انتخاب برای گزارش تخلف
    REASON_CHOICES = [
        ("spam", "هرزنامه یا تبلیغات"),
        ("abuse", "توهین و رفتار نامناسب"),
        ("irrelevant", "محتوای نامرتبط"),
        ("misinformation", "اطلاعات نادرست"),
        ("other", "سایر موارد"),
    ]

    # وضعیت رسیدگی به گزارش
    STATUS_CHOICES = [
        ("pending", "در انتظار بررسی"),
        ("reviewed", "بررسی شده"),
        ("rejected", "رد شده"),
    ]

    # کاربری که گزارش را ثبت کرده است
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="forum_reports",
        verbose_name="گزارش‌دهنده"
    )

    # موضوعی که گزارش شده است؛ در صورت گزارش پاسخ خالی می‌ماند
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
        verbose_name="موضوع گزارش‌شده"
    )

    # پاسخی که گزارش شده است؛ در صورت گزارش موضوع خالی می‌ماند
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
        verbose_name="پاسخ گزارش‌شده"
    )

    # دلیل گزارش
    reason = models.CharField(
        max_length=30,
        choices=REASON_CHOICES,
        verbose_name="دلیل گزارش"
    )

    # توضیحات تکمیلی گزارش‌دهنده
    description = models.TextField(
        blank=True,
        verbose_name="توضیحات تکمیلی"
    )

    # وضعیت فعلی رسیدگی به گزارش
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        verbose_name="وضعیت بررسی"
    )

    # زمان ثبت گزارش
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت گزارش"
    )

    # زمان آخرین تغییر وضعیت گزارش
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین ویرایش"
    )

    class Meta:
        verbose_name = "گزارش تخلف"
        verbose_name_plural = "گزارش‌های تخلف"
        ordering = ["-created_at"]

        # هر گزارش باید دقیقاً مربوط به یک موضوع یا یک پاسخ باشد
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(topic__isnull=False, post__isnull=True)
                    | models.Q(topic__isnull=True, post__isnull=False)
                ),
                name="report_exactly_one_target"
            )
        ]

    def __str__(self):
        return f"گزارش {self.id} - {self.get_status_display()}"


