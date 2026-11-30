from django.shortcuts import render
from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Avg, Count
from .forms import BookReviewForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.shortcuts import redirect
from .models import BookReview
from django.http import JsonResponse
from .models import Book, Category, BookReview, BookRating


def home(request):
    books = Book.objects.filter(
        is_active=True
    ).select_related("category").order_by("-created_at")

    categories = Category.objects.all()

    context = {
        "books": books,
        "categories": categories
    }

    return render(request, "books/home.html", context)


def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk, is_active=True)

    ratings = book.ratings.all()

    average_rating = ratings.aggregate(
        average=Avg("rating")
    )["average"]

    rating_count = ratings.count()

    user_rating = None

    if request.user.is_authenticated:
        user_rating = ratings.filter(
            user=request.user
        ).values_list("rating", flat=True).first()

    context = {
        "book": book,
        "average_rating": average_rating,
        "rating_count": rating_count,
        "user_rating": user_rating,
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

    if BookReview.objects.filter(book=book, user=request.user).exists():
        messages.error(request, "شما قبلاً برای این کتاب نظر ثبت کرده‌اید.")
        return redirect("book_detail", pk=book.pk)

    form = BookReviewForm(request.POST)

    if form.is_valid():
        review = form.save(commit=False)
        review.book = book
        review.user = request.user
        review.save()

        messages.success(
            request,
            "نظر شما ثبت شد و پس از تأیید مدیر نمایش داده می‌شود."
        )
    else:
        messages.error(request, "اطلاعات نظر معتبر نیست. لطفاً دوباره بررسی کنید.")

    return redirect("book_detail", pk=book.pk)


@login_required
@require_POST
def add_book_rating(request, pk):
    book = get_object_or_404(Book, pk=pk, is_active=True)

    try:
        rating = int(request.POST.get("rating"))
    except (TypeError, ValueError):
        return JsonResponse(
            {"success": False, "message": "امتیاز نامعتبر است."},
            status=400
        )

    if rating < 1 or rating > 5:
        return JsonResponse(
            {"success": False, "message": "امتیاز باید بین ۱ تا ۵ باشد."},
            status=400
        )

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