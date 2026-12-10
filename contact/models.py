from django.db import models
from django.conf import settings
# Create your models here.

class ContactMessage(models.Model):
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_messages",
        verbose_name="کاربر ارسال‌کننده"
    )
    
    name = models.CharField(
        max_length=100,
        verbose_name="نام و نام خانوادگی"
    )
    
    email = models.EmailField(
        blank=True,
        verbose_name="ایمیل"
    )

    subject = models.CharField(
        max_length=200,
        blank=True,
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
