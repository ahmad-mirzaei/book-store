
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q, Count, F
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from .forms import TopicForm, PostForm, VoteForm, TopicSearchForm
from .models import Topic, Post, Vote, Notification


def topic_list(request):
    """نمایش فهرست موضوعات تأییدشده انجمن"""

    topics = Topic.objects.filter(
        is_approved=True
    ).select_related(
        "category", "author"
    ).order_by("-created_at")

    paginator = Paginator(topics, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "forum/topic_list.html", {
        "page_obj": page_obj,
        "search_form": TopicSearchForm(),
    })


@login_required
def create_topic(request):
    """ایجاد موضوع جدید توسط کاربر"""

    if request.method == "POST":
        form = TopicForm(request.POST)

        if form.is_valid():
            topic = form.save(commit=False)
            topic.author = request.user

            base_slug = slugify(topic.title, allow_unicode=True)
            if not base_slug:
                base_slug = "topic"

            topic.slug = f"{base_slug[:200]}-{uuid.uuid4().hex[:8]}"
            topic.save()

            messages.success(
                request,
                "سؤال شما ثبت شد و پس از تأیید مدیر در انجمن نمایش داده می‌شود."
            )

            return redirect("forum:topic_detail", slug=topic.slug)

    else:
        form = TopicForm()

    return render(request, "forum/create_topic.html", {
        "form": form,
    })


def topic_detail(request, slug):
    """نمایش جزئیات سؤال و پاسخ‌های تأییدشده"""

    topic = get_object_or_404(
        Topic.objects.select_related(
            "category", "author"
        ).annotate(
            like_count=Count(
                "votes",
                filter=Q(votes__value=1),
            ),
            dislike_count=Count(
                "votes",
                filter=Q(votes__value=-1),
            ),
        ).annotate(
            score=F("like_count") - F("dislike_count")
        ),
        slug=slug,
    )

    if not topic.is_approved:
        if not request.user.is_authenticated:
            raise Http404

        if request.user != topic.author and not request.user.is_staff:
            raise Http404

    posts = topic.posts.filter(
        is_approved=True
    ).select_related(
        "author"
    ).annotate(
        like_count=Count(
            "votes",
            filter=Q(votes__value=1),
        ),
        dislike_count=Count(
            "votes",
            filter=Q(votes__value=-1),
        ),
    ).annotate(
        score=F("like_count") - F("dislike_count")
    ).order_by("created_at")

    return render(request, "forum/topic_detail.html", {
        "topic": topic,
        "posts": posts,
        "reply_form": PostForm(),
    })


@login_required
def create_post(request, slug):
    """ثبت پاسخ مستقیم به سؤال در انتظار تأیید مدیر"""

    if request.method != "POST":
        return redirect("forum:topic_detail", slug=slug)

    topic = get_object_or_404(Topic, slug=slug)

    if not topic.is_approved:
        messages.error(
            request,
            "تا زمانی که سؤال تأیید نشده، امکان پاسخ‌دادن وجود ندارد."
        )
        return redirect("forum:topic_detail", slug=slug)

    if topic.is_closed:
        messages.error(
            request,
            "این موضوع بسته شده و امکان پاسخ‌دادن ندارد."
        )
        return redirect("forum:topic_detail", slug=slug)

    form = PostForm(request.POST)

    if not form.is_valid():
        messages.error(request, "اطلاعات پاسخ معتبر نیست.")
        return redirect("forum:topic_detail", slug=slug)

    post = form.save(commit=False)
    post.topic = topic
    post.author = request.user
    post.save()

    messages.success(
        request,
        "پاسخ شما ثبت شد و پس از تأیید مدیر در انجمن نمایش داده می‌شود."
    )

    return redirect("forum:topic_detail", slug=slug)


@login_required
@require_POST
def vote_topic(request, topic_id):
    """ثبت یا تغییر رأی کاربر به یک سؤال"""

    topic = get_object_or_404(
        Topic,
        id=topic_id,
        is_approved=True,
    )

    if topic.is_closed:
        messages.error(request, "این سؤال بسته شده است.")
        return redirect("forum:topic_detail", slug=topic.slug)

    if topic.author_id == request.user.id:
        messages.error(request, "نمی‌توانید به سؤال خودتان رأی بدهید.")
        return redirect("forum:topic_detail", slug=topic.slug)

    form = VoteForm(request.POST)

    if not form.is_valid():
        messages.error(request, "نوع رأی معتبر نیست.")
        return redirect("forum:topic_detail", slug=topic.slug)

    try:
        with transaction.atomic():
            vote, created = Vote.objects.update_or_create(
                user=request.user,
                topic=topic,
                defaults={
                    "post": None,
                    "value": form.cleaned_data["value"],
                },
            )

            if created:
                Notification.objects.create(
                    recipient=topic.author,
                    actor=request.user,
                    notification_type="new_vote",
                    topic=topic,
                )

        messages.success(request, "رأی شما به سؤال ثبت شد.")

    except IntegrityError:
        messages.error(request, "ثبت رأی انجام نشد.")

    return redirect("forum:topic_detail", slug=topic.slug)


@login_required
@require_POST
def vote_post(request, post_id):
    """ثبت یا تغییر رأی کاربر به یک پاسخ"""

    post = get_object_or_404(
        Post.objects.select_related("topic", "author"),
        id=post_id,
        is_approved=True,
        topic__is_approved=True,
    )

    if post.topic.is_closed:
        messages.error(request, "این موضوع بسته شده است.")
        return redirect("forum:topic_detail", slug=post.topic.slug)

    if post.author_id == request.user.id:
        messages.error(request, "نمی‌توانید به پاسخ خودتان رأی بدهید.")
        return redirect("forum:topic_detail", slug=post.topic.slug)

    form = VoteForm(request.POST)

    if not form.is_valid():
        messages.error(request, "نوع رأی معتبر نیست.")
        return redirect("forum:topic_detail", slug=post.topic.slug)

    try:
        with transaction.atomic():
            vote, created = Vote.objects.update_or_create(
                user=request.user,
                post=post,
                defaults={
                    "topic": None,
                    "value": form.cleaned_data["value"],
                },
            )

            if created:
                Notification.objects.create(
                    recipient=post.author,
                    actor=request.user,
                    notification_type="new_vote",
                    topic=post.topic,
                    post=post,
                )

        messages.success(request, "رأی شما ثبت شد.")

    except IntegrityError:
        messages.error(request, "ثبت رأی انجام نشد.")

    return redirect("forum:topic_detail", slug=post.topic.slug)


def search_topics(request):
    """جست‌وجوی موضوعات تأییدشده"""

    form = TopicSearchForm(request.GET or None)

    topics = Topic.objects.filter(
        is_approved=True
    ).select_related(
        "category", "author"
    )

    if form.is_valid():
        query = form.cleaned_data["query"]

        if query:
            topics = topics.filter(
                Q(title__icontains=query) |
                Q(content__icontains=query)
            )

    topics = topics.order_by("-created_at")

    paginator = Paginator(topics, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "forum/topic_list.html", {
        "page_obj": page_obj,
        "search_form": form,
    })


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    """علامت‌گذاری اعلان به‌عنوان خوانده‌شده"""

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user,
    )

    notification.is_read = True
    notification.save(update_fields=["is_read"])

    if notification.topic:
        return redirect("forum:topic_detail", slug=notification.topic.slug)

    if notification.post:
        return redirect(
            "forum:topic_detail",
            slug=notification.post.topic.slug,
        )

    return redirect("forum:topic_list")


@login_required
@require_POST
def accept_post(request, post_id):
    """پذیرفتن پاسخ توسط نویسنده سؤال"""

    post = get_object_or_404(
        Post.objects.select_related("topic", "author"),
        id=post_id,
        is_approved=True,
        topic__is_approved=True,
    )

    topic = post.topic

    if topic.author_id != request.user.id:
        messages.error(
            request,
            "فقط نویسنده سؤال می‌تواند پاسخ را بپذیرد."
        )
        return redirect("forum:topic_detail", slug=topic.slug)

    if topic.is_closed or topic.is_solved:
        messages.error(request, "این موضوع بسته یا حل‌شده است.")
        return redirect("forum:topic_detail", slug=topic.slug)

    try:
        with transaction.atomic():
            Post.objects.filter(
                topic=topic,
                is_accepted=True,
            ).update(is_accepted=False)

            post.is_accepted = True
            post.save(update_fields=["is_accepted"])

            topic.is_solved = True
            topic.save(update_fields=["is_solved"])

            if post.author_id != request.user.id:
                Notification.objects.create(
                    recipient=post.author,
                    actor=request.user,
                    notification_type="accepted_answer",
                    topic=topic,
                    post=post,
                )

        messages.success(request, "پاسخ با موفقیت پذیرفته شد.")

    except IntegrityError:
        messages.error(request, "پذیرفتن پاسخ انجام نشد.")

    return redirect("forum:topic_detail", slug=topic.slug)
