from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, F, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import mark_safe
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods, require_POST

from notifications.services import notify_staff

from .forms import ArticleForm
from .models import Article, ArticleRating, BlogCategory
from .utils import render_markdown

# این نامک‌ها با آدرس صفحه‌ها تداخل دارند
RESERVED_SLUGS = {"write", "mine"}


def get_top_authors():
    return (
        get_user_model().objects.annotate(
            published_article_count=Count(
                "blog_articles",
                filter=Q(blog_articles__status=Article.Status.PUBLISHED),
            )
        )
        .filter(published_article_count__gt=0)
        .order_by("-published_article_count", "id")[:5]
    )


def make_slug(title_en):
    base = slugify(title_en)[:200]
    if not base:
        return ""

    slug, counter = base, 2
    while slug in RESERVED_SLUGS or Article.objects.filter(slug=slug).exists():
        slug = f"{base}-{counter}"
        counter += 1
    return slug


NAME_REQUIRED = "برای انتشار مقاله، ابتدا نام و نام خانوادگی خود را در پروفایل ثبت کنید."


def has_name(user):
    """نام باید دست‌کم دو حرف داشته باشد؛ شماره موبایل نام حساب نمی‌شود."""
    name = (user.full_name or "").strip()
    return sum(char.isalpha() for char in name) >= 2


def submit_article(request, article):
    """مقاله‌ی مدیر فوراً منتشر می‌شود؛ بقیه منتظر تأیید می‌مانند."""
    now = timezone.now()
    article.rejection_reason = ""
    article.submitted_at = now

    if request.user.is_staff:
        article.status = Article.Status.PUBLISHED
        article.published_at = article.published_at or now
        article.reviewed_by = request.user
        article.reviewed_at = now
    else:
        article.status = Article.Status.PENDING

    with transaction.atomic():
        article.save()

        if article.status == Article.Status.PENDING:
            notify_staff(
                title="مقاله‌ی جدید در انتظار تأیید",
                message=f"مقاله‌ی «{article.title}» منتظر بررسی است.",
                notification_type="article_pending",
                target_url=reverse("admin:blog_article_change", args=[article.pk]),
            )

    if article.status == Article.Status.PUBLISHED:
        messages.success(request, "مقاله منتشر شد.")
    else:
        messages.success(request, "مقاله با موفقیت برای بررسی مدیر ارسال شد.")


@login_required
@require_http_methods(["GET", "POST"])
def create_article(request):
    form = ArticleForm(request.POST or None, request.FILES or None)

    valid = request.method == "POST" and form.is_valid()

    if request.method == "POST" and not has_name(request.user):
        form.add_error(None, NAME_REQUIRED)
    elif valid:
        article = form.save(commit=False)
        article.slug = make_slug(article.title_en)

        if article.slug:
            article.author = request.user
            submit_article(request, article)
            return redirect("blog:my_articles")

        form.add_error("title_en", "عنوان انگلیسی باید شامل حروف یا عدد انگلیسی باشد.")

    return render(request, "blog/create_article.html", {
        "form": form,
        "needs_name": not has_name(request.user),
    })


@login_required
@require_http_methods(["GET", "POST"])
def edit_article(request, pk):
    article = get_object_or_404(Article, pk=pk, author=request.user)

    # مقاله‌ی منتشرشده را فقط مدیر می‌تواند ویرایش کند
    if article.status == Article.Status.PUBLISHED and not request.user.is_staff:
        messages.error(request, "مقاله‌ی منتشرشده قابل ویرایش نیست.")
        return redirect("blog:my_articles")

    form = ArticleForm(request.POST or None, request.FILES or None, instance=article)

    valid = request.method == "POST" and form.is_valid()

    if request.method == "POST" and not has_name(request.user):
        form.add_error(None, NAME_REQUIRED)
    elif valid:
        submit_article(request, form.save(commit=False))
        return redirect("blog:my_articles")

    return render(request, "blog/create_article.html", {
        "form": form,
        "is_edit": True,
        "needs_name": not has_name(request.user),
    })


@login_required
def my_articles(request):
    articles = Article.objects.filter(author=request.user).select_related(
        "category"
    ).order_by("-created_at")
    return render(request, "blog/my_articles.html", {
        "page_obj": Paginator(articles, 10).get_page(request.GET.get("page")),
    })


def article_list(request):
    articles = Article.objects.filter(
        status=Article.Status.PUBLISHED
    ).select_related("author", "category")

    query = request.GET.get("q", "").strip()[:100]
    if query:
        articles = articles.filter(
            Q(title__icontains=query)
            | Q(title_en__icontains=query)
            | Q(excerpt__icontains=query)
            | Q(content__icontains=query)
        )

    category = request.GET.get("category", "")
    if category:
        articles = articles.filter(category__slug=category)

    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "blog/article_list.html", {
        "page_obj": Paginator(articles, 8).get_page(request.GET.get("page")),
        "categories": BlogCategory.objects.filter(is_active=True),
        "current_category": category,
        "query": query,
        "extra_query": params.urlencode(),
        "top_authors": get_top_authors(),
    })


def rating_summary(article):
    data = article.ratings.aggregate(average=Avg("value"), count=Count("id"))
    average = round(data["average"] or 0, 1)
    return {"average": average, "count": data["count"], "percent": round(average * 20)}


@require_POST
def rate_article(request, slug):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"success": False, "message": "برای امتیاز دادن وارد حساب خود شوید."},
            status=403,
        )

    article = get_object_or_404(Article, slug=slug, status=Article.Status.PUBLISHED)

    if article.author_id == request.user.pk:
        return JsonResponse(
            {"success": False, "message": "به مقاله‌ی خودتان نمی‌توانید امتیاز بدهید."},
            status=403,
        )

    value = request.POST.get("value", "")
    if value not in {"1", "2", "3", "4", "5"}:
        return JsonResponse(
            {"success": False, "message": "امتیاز معتبر نیست."}, status=400
        )

    ArticleRating.objects.update_or_create(
        article=article, user=request.user, defaults={"value": int(value)}
    )

    return JsonResponse({
        "success": True,
        "message": "امتیاز شما ثبت شد.",
        "value": int(value),
        **rating_summary(article),
    })


def article_detail(request, slug):
    article = get_object_or_404(
        Article.objects.select_related("author", "category"), slug=slug
    )
    published = article.status == Article.Status.PUBLISHED

    # پیش‌نمایش مقاله‌ی منتشرنشده فقط برای نویسنده و مدیر
    if not published and not (
        request.user.is_staff or request.user.pk == article.author_id
    ):
        raise Http404

    # هر بازدیدکننده در هر نشست فقط یک بار شمرده می‌شود
    seen = request.session.get("seen_articles", [])
    if published and article.pk not in seen:
        Article.objects.filter(pk=article.pk).update(views=F("views") + 1)
        article.views += 1
        request.session["seen_articles"] = (seen + [article.pk])[-200:]

    article.rendered_content = mark_safe(render_markdown(article.content))

    my_rating = 0
    if request.user.is_authenticated:
        my_rating = article.ratings.filter(user=request.user).values_list(
            "value", flat=True
        ).first() or 0

    return render(request, "blog/article_detail.html", {
        "article": article,
        "rating": rating_summary(article),
        "my_rating": my_rating,
        "reading_minutes": max(1, round(len(article.content.split()) / 200)),
        "related": Article.objects.filter(
            status=Article.Status.PUBLISHED, category=article.category
        ).exclude(pk=article.pk)[:3],
        "top_authors": get_top_authors(),
    })
