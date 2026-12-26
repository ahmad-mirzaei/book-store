"""عدد موارد منتظر بررسی، کنار منوی پنل مدیریت."""

from blog.models import Article
from books.models import BookReview
from exercises.models import ExerciseSubmission
from forum.models import Post, Topic
from support.models import Ticket


def _badge(queryset):
    count = queryset.count()
    # اگر چیزی در انتظار نباشد، عددی نمایش داده نمی‌شود
    return count or ""


def pending_articles(request):
    return _badge(Article.objects.filter(status=Article.Status.PENDING))


def pending_topics(request):
    return _badge(Topic.objects.filter(is_approved=False))


def pending_posts(request):
    return _badge(Post.objects.filter(is_approved=False))


def pending_reviews(request):
    return _badge(BookReview.objects.filter(is_approved=False))


def pending_submissions(request):
    return _badge(ExerciseSubmission.objects.filter(status="pending"))


def new_tickets(request):
    return _badge(Ticket.objects.filter(status="new"))


# مجموع نوتیف‌های هر گروه، برای نمایش کنار عنوان اصلی سایدبار
def _total(request, *items):
    total = sum(
        badge(request) or 0
        for perm, badge in items
        if request.user.has_perm(perm)
    )
    return total or ""


def store_group(request):
    return _total(request, ("books.view_bookreview", pending_reviews))


def forum_group(request):
    return _total(
        request,
        ("forum.view_topic", pending_topics),
        ("forum.view_post", pending_posts),
    )


def blog_group(request):
    return _total(request, ("blog.view_article", pending_articles))


def exercises_group(request):
    return _total(request, ("exercises.view_exercisesubmission", pending_submissions))


def support_group(request):
    user = request.user
    if not (user.is_superuser or user.groups.filter(name="Support").exists()):
        return ""
    return _total(request, ("support.view_ticket", new_tickets))
