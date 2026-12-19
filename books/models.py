from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
# Create your models here.

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name = "نام دسته بندی")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    
    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"
    
    def __str__(self):
        return self.name


class Book(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, 
        related_name="books", verbose_name = "دسته بندی"
        )
    title = models.CharField(max_length=200, verbose_name = "عنوان")
    author = models.CharField(max_length=150, verbose_name = "نویسنده")
    description = models.TextField(verbose_name="توضیحات")
    price = models.PositiveBigIntegerField(help_text="قیمت به تومان",verbose_name = "قیمت(تومان)")
    weight = models.PositiveIntegerField(default=500,verbose_name = "وزن کتاب (گرم)",)
    pages = models.PositiveIntegerField(default=0,verbose_name = "تعداد صفحات")
    edition = models.PositiveIntegerField(default=1,verbose_name = "نوبت چاپ")
    stock = models.PositiveIntegerField(default=0, verbose_name = "تعداد")
    cover = models.ImageField(upload_to="books/covers/", blank=True, null=True, verbose_name = "تصویر")
    is_active = models.BooleanField(default=True, verbose_name = "فعال / غیرفعال")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ بروزرسانی")
    class Meta:
        verbose_name = "کتاب"
        verbose_name_plural = "کتاب‌ها"

    def __str__(self):
        return self.title


class BookImage(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="images", verbose_name="تصاویر")
    image = models.ImageField(upload_to="books/gallery/", verbose_name="تصویر")
    alt_text = models.CharField(max_length=200, blank=True, verbose_name="متن جایگزین")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")

    def __str__(self):
        return f"تصویر {self.book.title}"


class BookReview(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="کتاب"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="book_reviews",
        verbose_name="کاربر"
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="replies",
        verbose_name="پاسخ به"
    )

    comment = models.TextField(
        verbose_name="متن نظر"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت"
    )

    is_approved = models.BooleanField(
        default=False,
        verbose_name="تأیید شده"
    )

    class Meta:
        verbose_name = "نظر و پرسش کتاب"
        verbose_name_plural = "نظرات و پرسش‌های کتاب"
        ordering = ["-created_at"]

    def clean(self):
        super().clean()

        if self.parent_id:
            if self.parent.book_id != self.book_id:
                raise ValidationError(
                    "پاسخ باید متعلق به همان کتاب باشد."
                )

            if self.parent.parent_id is not None:
                raise ValidationError(
                    "امکان پاسخ به پاسخ‌ها وجود ندارد."
                )

    def __str__(self):
        return f"{self.user} - {self.book.title}"



class BookRating(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="ratings",
        verbose_name="کتاب"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="book_ratings",
        verbose_name="کاربر"
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5)
        ],
        verbose_name="امتیاز"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")

    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ بروزرسانی")

    class Meta:
        verbose_name = "امتیاز کتاب"
        verbose_name_plural = "امتیازهای کتاب"

        constraints = [
            models.UniqueConstraint(
                fields=["book", "user"],
                name="unique_user_book_rating"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.book.title}: {self.rating}"



