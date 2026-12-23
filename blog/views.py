
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import ArticleForm


@login_required
@require_http_methods(["GET", "POST"])
def create_article(request):

    if request.method == "POST":
        form = ArticleForm(request.POST, request.FILES)

        if form.is_valid():
            content_raw = request.POST.get("content", "")

            try:
                content = json.loads(content_raw)
            except (json.JSONDecodeError, TypeError):
                content = None

            if (
                not isinstance(content, dict)
                or not isinstance(content.get("blocks"), list)
                or not content["blocks"]
            ):
                form.add_error(None, "محتوای مقاله معتبر نیست.")
            else:
                article = form.save(commit=False)
                article.author = request.user
                article.content = content
                article.status = "pending"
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
