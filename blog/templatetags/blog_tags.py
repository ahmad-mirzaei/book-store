from django import template

from blog.models import Article

register = template.Library()


@register.inclusion_tag("blog/partials/home_articles.html")
def latest_articles(count=3):
    """سه مقاله‌ی تازه برای صفحه اصلی"""
    return {
        "articles": Article.objects.filter(
            status=Article.Status.PUBLISHED
        ).select_related("author", "category").order_by("-published_at")[:count],
    }
