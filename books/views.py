from django.shortcuts import render
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q, Avg, Count
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import BookReview
from django.http import JsonResponse
from .models import Book, Category, BookReview, BookRating
from django.http import JsonResponse
from django.db import IntegrityError, transaction
from .forms import BookReviewForm
from forum.models import Topic, Post
from accounts.models import User


def home(request):
    books = Book.objects.filter(
        is_active=True
    ).select_related("category").order_by("-created_at")

    categories = Category.objects.all()

    stats = {
        "topics_count": Topic.objects.filter(is_approved=True).count(),
        "posts_count": Post.objects.filter(is_approved=True).count(),
        "accepted_posts_count": Post.objects.filter(
            is_approved=True,
            is_accepted=True
        ).count(),
        "users_count": User.objects.count(),
    }

    context = {
        "books": books,
        "categories": categories,
        "stats": stats,
    }

    return render(request, "books/home.html", context)

def book_detail(request, pk):
    book = get_object_or_404(
        Book,
        pk=pk,
        is_active=True
    )

    # دریافت نظرات تأییدشده
    reviews = book.reviews.filter(
        is_approved=True
    ).select_related("user")

    # محاسبه میانگین امتیاز نظرات
    review_stats = reviews.aggregate(
        average=Avg("rating"),
        count=Count("id")
    )

    average_rating = review_stats["average"]
    rating_count = review_stats["count"]

    # فرم ثبت نظر
    review_form = BookReviewForm()

    # بررسی نظر قبلی کاربر
    user_review_exists = False

    if request.user.is_authenticated:
        user_review_exists = book.reviews.filter(
            user=request.user
        ).exists()

    context = {
        "book": book,
        "reviews": reviews,
        "average_rating": average_rating,
        "rating_count": rating_count,
        "review_form": review_form,
        "user_review_exists": user_review_exists,
    }

    return render(request, "books/detail.html", context)



@login_required
@require_POST
def add_book_review(request, pk):
    book = get_object_or_404(
        Book,
        pk=pk,
        is_active=True
    )

    if BookReview.objects.filter(
        book=book,
        user=request.user
    ).exists():
        messages.error(
            request,
            "شما قبلاً برای این کتاب نظر ثبت کرده‌اید."
        )
        return redirect("book_detail", pk=book.pk)

    form = BookReviewForm(request.POST)

    if form.is_valid():
        try:
            with transaction.atomic():
                review = form.save(commit=False)
                review.book = book
                review.user = request.user
                review.save()

            messages.success(
                request,
                "نظر شما ثبت شد و پس از تأیید مدیر نمایش داده می‌شود."
            )

        except IntegrityError:
            messages.error(
                request,
                "شما قبلاً برای این کتاب نظر ثبت کرده‌اید."
            )

    else:
        messages.error(
            request,
            "اطلاعات نظر معتبر نیست. لطفاً دوباره بررسی کنید."
        )

    return redirect("book_detail", pk=book.pk)



@require_POST
def add_book_rating(request, pk):
    # بررسی ورود کاربر
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "برای ثبت امتیاز، ابتدا وارد حساب کاربری خود شوید."
        }, status=401)

    book = get_object_or_404(Book, pk=pk, is_active=True)

    # اعتبارسنجی امتیاز
    try:
        rating = int(request.POST.get("rating"))
    except (TypeError, ValueError):
        return JsonResponse({
            "success": False,
            "message": "امتیاز نامعتبر است."
        }, status=400)

    if rating < 1 or rating > 5:
        return JsonResponse({
            "success": False,
            "message": "امتیاز باید بین ۱ تا ۵ باشد."
        }, status=400)

    # ثبت یا به‌روزرسانی امتیاز
    BookRating.objects.update_or_create(
        book=book,
        user=request.user,
        defaults={"rating": rating}
    )

    return JsonResponse({
        "success": True,
        "rating": rating,
        "message": "امتیاز شما ثبت شد."
    })

