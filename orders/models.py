from django.db import models
from books.models import Book
import uuid
import secrets
import string
import jdatetime
from django.utils import timezone




def generate_tracking_code():
    characters = string.ascii_uppercase + string.digits

    while True:
        code = ''.join(
            secrets.choice(characters)
            for _ in range(12)
        )

        if not Order.objects.filter(tracking_code=code).exists():
            return code


class Order(models.Model):

    created_at = models.DateTimeField(auto_now_add=True, verbose_name = "تاریخ ایجاد")

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="کاربر"
    )
        
    @property
    def created_at_jalali(self):
        if self.created_at:
            local_time = timezone.localtime(self.created_at)
            return jdatetime.datetime.fromgregorian(
                datetime=local_time.replace(tzinfo=None)
            ).strftime('%Y/%m/%d - %H:%M')

        return '-'
        
    STATUS_CHOICES = [
        ("pending", "در انتظار پرداخت"),
        ("paid", "پرداخت شده"),
        ("cancelled", "لغو شده"),
    ]
    full_name = models.CharField(
    max_length=150,
    verbose_name="نام و نام خانوادگی"
)

    phone = models.CharField(
        max_length=15,
        verbose_name="شماره تماس"
    )

    address = models.TextField(
        verbose_name="آدرس کامل"
    )

    postal_code = models.CharField(
        max_length=10,
        verbose_name="کد پستی"
    )
        
    tracking_code = models.CharField(
        max_length=12,
        default=generate_tracking_code,
        unique=True,
        editable=False,
        verbose_name="کد پیگیری"
    )
        
# created_at = models.DateTimeField(auto_now_add=True, verbose_name = "تاریخ ایجاد")

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        verbose_name = "وضعیت"
    )

    class Meta:
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"

    def __str__(self):
        return f"سفارش شماره {self.id}"

    def get_total_price(self):
        return sum(
            item.price * item.quantity
            for item in self.items.all()
        )


class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name = "سفارش",
    )

    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        verbose_name = "کتاب",
    )

    price = models.PositiveBigIntegerField(verbose_name = "قیمت(تومان)")
    quantity = models.PositiveIntegerField(verbose_name = "تعداد")

    def __str__(self):
        return self.book.title