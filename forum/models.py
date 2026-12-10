from django.db import models
from django.conf import settings
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="نام دسته‌بندی")
    slug = models.SlugField(max_length=120, unique=True, verbose_name="نامک")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    is_active = models.BooleanField(default=True, verbose_name="فعال بودن")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")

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
    content = models.TextField(verbose_name="متن موضوع")
    code = models.TextField(
        blank=True,
        verbose_name="کد پایتون سؤال"
    )
    is_approved = models.BooleanField(
        default=False,
        verbose_name="تأیید شده توسط مدیر"
    )
    is_solved = models.BooleanField(
        default=False,
        verbose_name="حل‌شده"
    )
    is_closed = models.BooleanField(
        default=False,
        verbose_name="بسته‌شده"
    )
    score = models.IntegerField(
        default=0,
        verbose_name="امتیاز"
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
        indexes = [
            models.Index(
                fields=["is_approved", "-created_at"],
                name="topic_approved_date_idx",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            if self.pk is None:
                super().save(*args, **kwargs)

            self.slug = f"topic-{self.pk}"
            super().save(update_fields=["slug"])
            return

        super().save(*args, **kwargs)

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
    content = models.TextField(blank=True, verbose_name="متن پاسخ")
    code = models.TextField(blank=True, verbose_name="کد پایتون پاسخ")
    is_accepted = models.BooleanField(default=False, verbose_name="پاسخ پذیرفته‌شده")
    is_approved = models.BooleanField(default=False, verbose_name="تأیید شده")
    score = models.IntegerField(default=0, verbose_name="امتیاز")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخرین ویرایش")

    class Meta:
        verbose_name = "پاسخ"
        verbose_name_plural = "پاسخ‌ها"
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["topic"],
                condition=models.Q(is_accepted=True),
                name="unique_accepted_post_per_topic",
            ),
        ]
        indexes = [
            models.Index(
                fields=["topic", "is_approved"],
                name="post_topic_approved_idx",
            ),
            models.Index(
                fields=["author", "is_approved"],
                name="post_author_approved_idx",
            ),
        ]

    def __str__(self):
        return f"پاسخ به: {self.topic.title}"


class Vote(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="forum_votes",
        verbose_name="کاربر"
    )
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="votes",
        verbose_name="سؤال"
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="votes",
        verbose_name="پاسخ"
    )
    value = models.SmallIntegerField(
        choices=[
            (1, "مثبت"),
            (-1, "منفی"),
            (0, "بدون رأی"),
        ]   
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت رأی")

    class Meta:
        verbose_name = "رأی"
        verbose_name_plural = "رأی‌ها"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "post"],
                condition=models.Q(post__isnull=False),
                name="unique_user_post_vote",
            ),
            models.UniqueConstraint(
                fields=["user", "topic"],
                condition=models.Q(topic__isnull=False),
                name="unique_user_topic_vote",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(topic__isnull=False, post__isnull=True) |
                    models.Q(topic__isnull=True, post__isnull=False)
                ),
                name="vote_has_exactly_one_target",
            ),
        ]

    def __str__(self):
        target = self.topic_id if self.topic_id else self.post_id
        return f"{self.user} - {target} - {self.value}"


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="forum_notifications",
        verbose_name="دریافت‌کننده"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_forum_notifications",
        verbose_name="ایجادکننده اعلان"
    )
    notification_type = models.CharField(
        max_length=50,
        choices=[
            ("new_reply", "پاسخ جدید"),
            ("accepted_answer", "پذیرفته شدن پاسخ"),
            ("new_vote", "رأی جدید"),
        ],
        verbose_name="نوع اعلان"
    )
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
        verbose_name="موضوع مرتبط"
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
        verbose_name="پاسخ مرتبط"
    )
    is_read = models.BooleanField(default=False, verbose_name="خوانده شده")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")

    class Meta:
        verbose_name = "اعلان"
        verbose_name_plural = "اعلان‌ها"
        ordering = ["-created_at"]

    def __str__(self):
        return f"اعلان برای {self.recipient}"