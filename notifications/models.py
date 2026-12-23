
from django.conf import settings
from django.db import models


class Notification(models.Model):

    NOTIFICATION_TYPES = [
        ('ticket_new', 'تیکت جدید'),
        ('ticket_reply', 'پاسخ تیکت'),
        ('forum_topic_approved', 'تأیید موضوع انجمن'),
        ('forum_post_approved', 'تأیید پاسخ انجمن'),
        ('forum_new_reply', 'پاسخ جدید در انجمن'),
        ('forum_topic_pending', 'سؤال در انتظار تأیید'),
        ('forum_post_pending', 'پاسخ در انتظار تأیید'),
        ('forum_vote', 'رأی در انجمن'),
        ('forum_answer_accepted', 'پذیرفته شدن پاسخ'),
        ('exercise_approved', 'تأیید پاسخ تمرین'),
        ('exercise_pending', 'تمرین در انتظار بررسی'),
        ('exercise_rejected', 'رد پاسخ تمرین'),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='دریافت‌کننده'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='عنوان'
    )

    message = models.TextField(
        verbose_name='متن اعلان'
    )

    notification_type = models.CharField(
        max_length=50,
        choices=NOTIFICATION_TYPES,
        verbose_name='نوع اعلان'
    )

    target_url = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='لینک مقصد'
    )

    is_read = models.BooleanField(
        default=False,
        verbose_name='خوانده‌شده'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='زمان ایجاد'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'اعلان'
        verbose_name_plural = 'اعلان‌ها'

    def __str__(self):
        return f'{self.title} - {self.recipient}'
