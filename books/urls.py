from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("book/<int:pk>/", views.book_detail, name="book_detail"),
    path("book/<int:pk>/review/", views.add_book_review, name="add_book_review"),
]