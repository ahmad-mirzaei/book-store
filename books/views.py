from django.shortcuts import render
from .models import Book, Category
from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Avg, Count
from .forms import BookReviewForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.shortcuts import redirect
from .models import BookReview


def home(request):
    books = Book.objects.filter(is_active=True, stock__gt=0).select_related("category").order_by("-created_at") 
    categories = Category.objects.all()
    context = {"books": books, "categories": categories,}
    return render(request, "books/home.html", context)


def book_detail(request, pk):
    book = get_object_or_404(
        Book,
        pk=pk,
        is_active=True
    )

    reviews = book.reviews.filter(
        is_approved=True
    ).select_related("user")

    average_rating = reviews.aggregate(
        average=Avg("rating")
    )["average"]

    review_count = reviews.count()

    context = {
        "book": book,
        "reviews": reviews,
        "average_rating": average_rating,
        "review_count": review_count,
        "review_form": BookReviewForm(),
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