
from django.conf import settings
from django.db import models


class Ticket(models.Model):

    class Category(models.TextChoices):
        ORDER = "order", "سفارش"
        PAYMENT = "payment", "پرداخت"
        ACCOUNT = "account", "حساب کاربری"
        PRODUCT = "product", "محصولات"
        OTHER = "other", "سایر موارد"

    class Status(models.TextChoices):
        NEW = "new", "جدید"
        IN_PROGRESS = "in_progress", "در حال بررسی"
        ANSWERED = "answered", "پاسخ داده شده"
        WAITING_USER = "waiting_user", "منتظر پاسخ کاربر"
        CLOSED = "closed", "بسته شده"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_tickets",
        verbose_name="کاربر"
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_support_tickets",
        verbose_name="پشتیبان مسئول"
    )

    ticket_number = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        verbose_name="شماره تیکت"
    )

    subject = models.CharField(
        max_length=200,
        verbose_name="موضوع"
    )

    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
        verbose_name="دسته‌بندی"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name="وضعیت"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ایجاد"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین بروزرسانی"
    )

    closed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ بسته شدن"
    )

    class Meta:
        verbose_name = "تیکت"
        verbose_name_plural = "تیکت‌ها"
        ordering = ["-updated_at"]

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            super().save(*args, **kwargs)
            self.ticket_number = f"T-{self.pk:08d}"
            Ticket.objects.filter(pk=self.pk).update(
                ticket_number=self.ticket_number
            )
            return

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ticket_number} - {self.subject}"


class TicketMessage(models.Model):

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="تیکت"
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="support_messages",
        verbose_name="فرستنده"
    )

    message = models.TextField(
        verbose_name="متن پیام"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ارسال"
    )

    is_read = models.BooleanField(
        default=False,
        verbose_name="خوانده شده"
    )

    class Meta:
        verbose_name = "پیام تیکت"
        verbose_name_plural = "پیام‌های تیکت"
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.ticket.ticket_number} - {self.sender}"
