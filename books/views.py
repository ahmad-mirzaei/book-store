from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Avg, Count
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.db import IntegrityError, transaction

from .models import (
    Book,
    Category,
    BookReview,
    BookRating,
)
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



def build_review_tree(reviews):
    """
    ساختاردهی نظرات و پاسخ‌ها برای نمایش زیر نظر اصلی.
    """

    review_map = {}

    for review in reviews:
        review.replies_list = []
        review_map[review.pk] = review

    roots = []

    for review in reviews:
        if review.parent_id is None:
            roots.append(review)

        elif review.parent_id in review_map:
            parent = review_map[review.parent_id]
            parent.replies_list.append(review)

    return roots



def book_detail(request, pk):
    book = get_object_or_404(
        Book,
        pk=pk,
        is_active=True
    )

    # دریافت نظرات و پاسخ‌های تأییدشده
    reviews = list(
        book.reviews.filter(
            is_approved=True
        ).select_related(
            "user",
            "parent"
        ).order_by("created_at")
    )

    # محاسبه میانگین و تعداد امتیازها از BookRating
    rating_stats = book.ratings.aggregate(
        average=Avg("rating"),
        count=Count("id")
    )

    average_rating = rating_stats["average"]
    rating_count = rating_stats["count"]

    # دریافت امتیاز ثبت‌شده کاربر فعلی
    user_rating = None

    if request.user.is_authenticated:
        user_rating = book.ratings.filter(
            user=request.user
        ).values_list(
            "rating",
            flat=True
        ).first()

    # ساختاردهی نظرات و پاسخ‌ها
    review_roots = build_review_tree(reviews)

    review_form = BookReviewForm()

    context = {
        "book": book,
        "reviews": review_roots,
        "average_rating": average_rating,
        "rating_count": rating_count,
        "user_rating": user_rating,
        "review_form": review_form,
    }

    return render(
        request,
        "books/detail.html",
        context
    )



@login_required
@require_POST
def add_book_review(request, pk):
    book = get_object_or_404(
        Book,
        pk=pk,
        is_active=True
    )

    parent_id = request.POST.get("parent_id", "").strip()

    # ثبت پاسخ به نظر اصلی
    if parent_id:
        parent = get_object_or_404(
            BookReview,
            pk=parent_id,
            book=book,
            is_approved=True,
            parent__isnull=True
        )

        content = request.POST.get("comment", "").strip()

        if not content or len(content) < 10 or len(content) > 2000:
            messages.error(
                request,
                "متن پاسخ باید بین ۱۰ تا ۲۰۰۰ کاراکتر باشد."
            )
            return redirect("book_detail", pk=book.pk)

        review = BookReview(
            book=book,
            user=request.user,
            parent=parent,
            comment=content,
            is_approved=request.user.is_staff or request.user.is_superuser,
        )

        try:
            review.full_clean()
            review.save()

            messages.success(
                request,
                "پیام شما منتشر شد."
                if review.is_approved else
                "پیام شما ثبت شد و پس از تأیید مدیر نمایش داده می‌شود."
            )

        except ValidationError:
            messages.error(
                request,
                "اطلاعات پاسخ معتبر نیست."
            )

        return redirect("book_detail", pk=book.pk)

    # ثبت نظر یا پرسش اصلی
    form = BookReviewForm(request.POST)

    if form.is_valid():
        review = form.save(commit=False)
        review.book = book
        review.user = request.user
        review.parent = None
        review.is_approved = request.user.is_staff or request.user.is_superuser
        review.save()

        messages.success(
            request,
            "پاسخ شما منتشر شد."
            if review.is_approved else
            "پاسخ شما ثبت شد و پس از تأیید مدیر نمایش داده می‌شود."
        )

    else:
        messages.error(
            request,
            "اطلاعات پیام معتبر نیست. لطفاً دوباره بررسی کنید."
        )

    return redirect("book_detail", pk=book.pk)



@login_required
@require_POST
def add_book_discussion(request, pk):
    book = get_object_or_404(
        Book,
        pk=pk,
        is_active=True
    )

    content = request.POST.get("content", "").strip()
    parent_id = request.POST.get("parent_id", "").strip()

    if not content:
        messages.error(
            request,
            "متن پیام نمی‌تواند خالی باشد."
        )
        return redirect("book_detail", pk=book.pk)

    parent = None

    if parent_id:
        parent = get_object_or_404(
            pk=parent_id,
            book=book,
            is_approved=True
        )

        # جلوگیری از پاسخ به پاسخ
        if parent.parent_id is not None:
            messages.error(
                request,
                "امکان پاسخ به پاسخ‌ها وجود ندارد."
            )
            return redirect("book_detail", pk=book.pk)
    
    return redirect("book_detail", pk=book.pk)



@require_POST
def add_book_rating(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "برای ثبت امتیاز، ابتدا وارد حساب کاربری خود شوید."
        }, status=401)

    book = get_object_or_404(
        Book,
        pk=pk,
        is_active=True
    )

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

    BookRating.objects.update_or_create(
        book=book,
        user=request.user,
        defaults={"rating": rating}
    )

    return JsonResponse({
        "success": True,
        "rating": rating,
        "message": "امتیاز شما ثبت یا به‌روزرسانی شد."
    })
