from django.db import models

# Create your models here.

from django.db import models


class ContactMessage(models.Model):
    name = models.CharField(
        max_length=100,
        verbose_name="نام و نام خانوادگی"
    )
    email = models.EmailField(verbose_name="ایمیل")
    subject = models.CharField(
        max_length=200,
        verbose_name="موضوع پیام"
    )
    message = models.TextField(verbose_name="متن پیام")
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ارسال"
    )
    is_read = models.BooleanField(
        default=False,
        verbose_name="خوانده شده"
    )

    class Meta:
        db_table = "books_contactmessage"
        verbose_name = "پیام تماس"
        verbose_name_plural = "پیام‌های تماس"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.subject}"
