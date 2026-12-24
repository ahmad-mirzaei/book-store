
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.html import mark_safe
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from .forms import ArticleForm
from .models import Article
from .utils import render_markdown



def get_top_authors():
    User = get_user_model()

    return (
        User.objects.annotate(
            published_article_count=Count(
                "blog_articles",
                filter=Q(
                    blog_articles__status=Article.Status.PUBLISHED
                )
            )
        )
        .filter(published_article_count__gt=0)
        .order_by("-published_article_count", "id")[:5]
    )


@login_required
@require_http_methods(["GET", "POST"])
def create_article(request):

    if request.method == "POST":
        form = ArticleForm(request.POST, request.FILES)

        if form.is_valid():
            article = form.save(commit=False)

            # ساخت نامک از عنوان انگلیسی
            base_slug = slugify(article.title_en)

            if not base_slug:
                form.add_error(
                    "title_en",
                    "عنوان انگلیسی باید شامل حروف و اعداد معتبر باشد."
                )

            else:
                slug = base_slug
                counter = 2

                while Article.objects.filter(slug=slug).exists():
                    slug = f"{base_slug}-{counter}"
                    counter += 1

                article.slug = slug
                article.author = request.user
                article.status = Article.Status.PENDING
                article.submitted_at = timezone.now()

                article.save()

                messages.success(
                    request,
                    "مقاله با موفقیت برای بررسی مدیر ارسال شد."
                )

                return redirect("blog:create_article")

    else:
        form = ArticleForm()

    return render(
        request,
        "blog/create_article.html",
        {"form": form}
    )


def article_list(request):

    articles = Article.objects.filter(
        status=Article.Status.PUBLISHED
    ).select_related(
        "author",
        "category"
    )

    return render(
        request,
        "blog/article_list.html",
        {
            "articles": articles,
            "top_authors": get_top_authors(),
        }
    )


def article_detail(request, slug):

    article = get_object_or_404(
        Article.objects.select_related(
            "author",
            "category"
        ),
        slug=slug,
        status=Article.Status.PUBLISHED
    )

    # افزایش تعداد بازدید
    Article.objects.filter(pk=article.pk).update(
        views=F("views") + 1
    )

    article.refresh_from_db(fields=["views"])

    # تبدیل Markdown به HTML پاک‌سازی‌شده
    article.rendered_content = mark_safe(
        render_markdown(article.content)
    )
    
    return render(
        request,
        "blog/article_detail.html",
        {
            "article": article,
            "top_authors": get_top_authors(),
        }
    )