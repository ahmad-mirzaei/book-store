
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),

    path(
        "book/<int:pk>/",
        views.book_detail,
        name="book_detail"
    ),

    path(
        "book/<int:pk>/review/",
        views.add_book_review,
        name="add_book_review"
    ),

    path(
        "book/<int:pk>/rate/",
        views.add_book_rating,
        name="add_book_rating"
    ),

    # مسیر موقت سازگاری با قالب‌های قبلی
    path(
        "book/<int:pk>/discussion/",
        views.add_book_review,
        name="add_book_discussion"
    ),
]
