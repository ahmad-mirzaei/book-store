from django.contrib.auth import get_user_model
from forum.models import Topic, Post
from books.models import Book


def site_statistics(request):
    User = get_user_model()

    return {
        "site_stats": {
            "users": User.objects.count(),
            "topics": Topic.objects.count(),
            "answers": Post.objects.count(),
            "books": Book.objects.count(),
        }
    }

def latest_forum_topic(request):
    latest_topic = (
        Topic.objects
        .filter(is_approved=True)
        .only("title", "slug")
        .order_by("-created_at")
        .first()
    )

    return {
        "latest_forum_topic": latest_topic
    }


def latest_topics(request):
    topics = (
        Topic.objects
        .filter(is_approved=True)
        .select_related("author")
        .order_by("-created_at")[:3]
    )

    return {
        "latest_topics": topics,
    }



def site_statistics(request):
    User = get_user_model()

    return {
        "site_stats": {
            "users": User.objects.count(),
            "topics": Topic.objects.count(),
            "answers": Post.objects.filter(is_approved=True).count(),
            "best_answers": Post.objects.filter(
                is_approved=True,
                is_accepted=True
            ).count(),
            "books": Book.objects.count(),
        }
    }