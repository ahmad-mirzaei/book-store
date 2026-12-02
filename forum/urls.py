from django.urls import path
from . import views

app_name = "forum"

urlpatterns = [
    path("", views.topic_list, name="topic_list"),
    path("create/", views.create_topic, name="create_topic"),
    path("search/", views.search_topics, name="search_topics"),
    path("<str:slug>/reply/", views.create_post, name="create_post"),
    path("vote/<int:post_id>/", views.vote_post, name="vote_post"),
    path("report/", views.create_report, name="create_report"),
    path(
        "notifications/<int:notification_id>/read/",
        views.mark_notification_read,
        name="mark_notification_read",
    ),
    path("<str:slug>/", views.topic_detail, name="topic_detail"),
    path("accept/<int:post_id>/", views.accept_post, name="accept_post",),
    
]