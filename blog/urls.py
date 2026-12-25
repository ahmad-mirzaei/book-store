from django.urls import path

from . import views

app_name = "blog"

urlpatterns = [
    path("", views.article_list, name="article_list"),
    path("write/", views.create_article, name="create_article"),
    path("mine/", views.my_articles, name="my_articles"),
    path("mine/<int:pk>/edit/", views.edit_article, name="edit_article"),
    path("<str:slug>/rate/", views.rate_article, name="rate_article"),
    path("<str:slug>/", views.article_detail, name="article_detail"),
]
