import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from .forms import TopicForm, PostForm, VoteForm, TopicSearchForm
from .models import Topic, Post, Vote, Notification

from django.db.models import (
    Count, Sum, Value, IntegerField,
    OuterRef, Subquery, Q, F,
    ExpressionWrapper,
)
from django.db.models.functions import Coalesce
from django.contrib.auth import get_user_model
from accounts.models import User
from django.template.loader import render_to_string

User = get_user_model()



def topic_list(request):
    """نمایش فهرست موضوعات، ۱۰ کاربر برتر و آمار انجمن"""

    # فهرست موضوعات همراه با تعداد پاسخ‌های تأییدشده
    topics = Topic.objects.filter(
        is_approved=True
    ).select_related(
        "category", "author"
    ).annotate(
        reply_count=Count(
            "posts",
            filter=Q(posts__is_approved=True)
        )
    ).order_by("-created_at")

    paginator = Paginator(topics, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    # امتیاز طرح سؤال
    topic_points = Topic.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
    ).order_by().values("author").annotate(
        total=Count("id")
    ).values("total")

    # امتیاز پاسخ دادن
    post_points = Post.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
    ).order_by().values("author").annotate(
        total=Count("id")
    ).values("total")

    # امتیاز پاسخ پذیرفته‌شده
    accepted_points = Post.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
        is_accepted=True,
    ).order_by().values("author").annotate(
        total=Count("id")
    ).values("total")

    # امتیاز رأی‌های دریافتی برای سؤال‌ها
    topic_likes = Vote.objects.filter(
        topic__author=OuterRef("pk"),
        topic__is_approved=True,
    ).order_by().values(
        "topic__author"
    ).annotate(
        total=Sum("value")
    ).values("total")

    # امتیاز رأی‌های دریافتی برای پاسخ‌ها
    post_likes = Vote.objects.filter(
        post__author=OuterRef("pk"),
        post__is_approved=True,
    ).order_by().values(
        "post__author"
    ).annotate(
        total=Sum("value")
    ).values("total")

    # جدول ۱۰ کاربر برتر
    leaderboard = User.objects.annotate(
        topic_points=Coalesce(
            Subquery(topic_points),
            Value(0),
            output_field=IntegerField(),
        ),
        post_points=Coalesce(
            Subquery(post_points),
            Value(0),
            output_field=IntegerField(),
        ),
        accepted_points=Coalesce(
            Subquery(accepted_points),
            Value(0),
            output_field=IntegerField(),
        ),
        topic_likes=Coalesce(
            Subquery(topic_likes),
            Value(0),
            output_field=IntegerField(),
        ),
        post_likes=Coalesce(
            Subquery(post_likes),
            Value(0),
            output_field=IntegerField(),
        ),
    ).annotate(
        total_points=ExpressionWrapper(
            F("topic_points")
            + F("post_points") * 2
            + F("accepted_points") * 3
            + F("topic_likes")
            + F("post_likes"),
            output_field=IntegerField(),
        )
    ).filter(
        total_points__gt=0
    ).order_by(
        "-total_points",
        "id",
    )[:10]

    # آمار انجمن
    stats = {
        "total_topics": Topic.objects.filter(
            is_approved=True
        ).count(),

        "total_posts": Post.objects.filter(
            is_approved=True
        ).count(),

        "total_accepted_posts": Post.objects.filter(
            is_approved=True,
            is_accepted=True,
        ).count(),

        "total_users": User.objects.count(),
    }
    
    return render(request, "forum/topic_list.html", {
        "page_obj": page_obj,
        "search_form": TopicSearchForm(),
        "leaderboard": leaderboard,
        "stats": stats,
    })



@login_required
def create_topic(request):
    """ایجاد موضوع جدید توسط کاربر"""

    if request.method == "POST":
        form = TopicForm(request.POST)

        if form.is_valid():
            topic = form.save(commit=False)
            topic.author = request.user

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


def topic_detail(request, slug, reply_form=None):
    """نمایش جزئیات سؤال، پاسخ‌ها، رتبه‌بندی و آمار انجمن"""

    topic = get_object_or_404(
        Topic.objects.select_related("category", "author"),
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
    ).order_by(
        "-is_accepted",
        "-score",
        "created_at"
    )

    paginator = Paginator(posts, 10)
    posts_page = paginator.get_page(request.GET.get("posts_page"))

    # امتیاز طرح سؤال
    topic_points = Topic.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
    ).order_by().values("author").annotate(
        total=Count("id")
    ).values("total")

    # امتیاز پاسخ دادن
    post_points = Post.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
    ).order_by().values("author").annotate(
        total=Count("id")
    ).values("total")

    # امتیاز پاسخ پذیرفته‌شده
    accepted_points = Post.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
        is_accepted=True,
    ).order_by().values("author").annotate(
        total=Count("id")
    ).values("total")

    # امتیاز رأی‌های دریافتی برای سؤال‌ها
    topic_likes = Vote.objects.filter(
        topic__author=OuterRef("pk"),
        topic__is_approved=True,
    ).order_by().values(
        "topic__author"
    ).annotate(
        total=Sum("value")
    ).values("total")

    # امتیاز رأی‌های دریافتی برای پاسخ‌ها
    post_likes = Vote.objects.filter(
        post__author=OuterRef("pk"),
        post__is_approved=True,
    ).order_by().values(
        "post__author"
    ).annotate(
        total=Sum("value")
    ).values("total")

    # جدول ۱۰ عضو برتر
    leaderboard = User.objects.annotate(
        topic_points=Coalesce(
            Subquery(topic_points),
            Value(0),
            output_field=IntegerField(),
        ),
        post_points=Coalesce(
            Subquery(post_points),
            Value(0),
            output_field=IntegerField(),
        ),
        accepted_points=Coalesce(
            Subquery(accepted_points),
            Value(0),
            output_field=IntegerField(),
        ),
        topic_likes=Coalesce(
            Subquery(topic_likes),
            Value(0),
            output_field=IntegerField(),
        ),
        post_likes=Coalesce(
            Subquery(post_likes),
            Value(0),
            output_field=IntegerField(),
        ),
    ).annotate(
        total_points=ExpressionWrapper(
            F("topic_points")
            + F("post_points") * 2
            + F("accepted_points") * 3
            + F("topic_likes")
            + F("post_likes"),
            output_field=IntegerField(),
        )
    ).filter(
        total_points__gt=0
    ).order_by(
        "-total_points",
        "id",
    )[:10]

    # آمار انجمن
    stats = {
        "total_topics": Topic.objects.filter(
            is_approved=True
        ).count(),

        "total_posts": Post.objects.filter(
            is_approved=True
        ).count(),

        "total_accepted_posts": Post.objects.filter(
            is_approved=True,
            is_accepted=True,
        ).count(),

        "total_users": User.objects.count(),
    }

    return render(request, "forum/topic_detail.html", {
        "topic": topic,
        "posts": posts_page,
        "posts_page": posts_page,
        "reply_form": reply_form if reply_form is not None else PostForm(),
        "leaderboard": leaderboard,
        "stats": stats,
        "reply_form_invalid": reply_form is not None and not reply_form.is_valid(),
    })



@login_required
def create_post(request, slug):
    """ثبت پاسخ با پشتیبانی از AJAX و ارسال معمولی فرم."""

    if request.method != "POST":
        return redirect("forum:topic_detail", slug=slug)

    is_ajax = (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
    )

    topic = get_object_or_404(Topic, slug=slug)

    if not topic.is_approved:
        error_message = (
            "تا زمانی که سؤال تأیید نشده، امکان پاسخ‌دادن وجود ندارد."
        )

        if is_ajax:
            return JsonResponse({
                "success": False,
                "message": error_message,
            }, status=403)

        messages.error(request, error_message)
        return redirect("forum:topic_detail", slug=slug)

    if topic.is_closed:
        error_message = (
            "این موضوع بسته شده و امکان پاسخ‌دادن وجود ندارد."
        )

        if is_ajax:
            return JsonResponse({
                "success": False,
                "message": error_message,
            }, status=403)

        messages.error(request, error_message)
        return redirect("forum:topic_detail", slug=slug)

    form = PostForm(request.POST)

    if not form.is_valid():

        if is_ajax:
            return JsonResponse({
                "success": False,
                "errors": {
                    field: errors
                    for field, errors in form.errors.items()
                },
                "message": (
                    form.non_field_errors()[0]
                    if form.non_field_errors()
                    else "لطفاً خطاهای فرم را برطرف کنید."
                ),
            }, status=400)

        return topic_detail(request, slug, reply_form=form)

    post = form.save(commit=False)
    post.topic = topic
    post.author = request.user
    post.is_approved = request.user.is_staff
    post.save()

    if post.is_approved:
        success_message = "پاسخ شما با موفقیت در انجمن منتشر شد."
    else:
        success_message = (
            "پاسخ شما ثبت شد و پس از تأیید مدیر در انجمن نمایش داده می‌شود."
        )

    if is_ajax:

        post_html = ""

        if post.is_approved:
            post_html = render_to_string(
                "forum/partials/post_card.html",
                {
                    "post": post,
                    "topic": topic,
                    "user": request.user,
                },
                request=request,
            )

        return JsonResponse({
            "success": True,
            "message": success_message,
            "approved": post.is_approved,
            "post_html": post_html,
        })

    messages.success(request, success_message)

    return redirect("forum:topic_detail", slug=slug)



@login_required
@require_POST
def vote_topic(request, topic_id):
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    def respond(message, success=True, status=200, score=None):
        if is_ajax:
            data = {"success": success, "message": message}
            if score is not None:
                data["score"] = score
            return JsonResponse(data, status=status)

        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)

        return redirect("forum:topic_detail", slug=topic.slug)

    form = VoteForm(request.POST)

    if not form.is_valid():
        if is_ajax:
            return JsonResponse(
                {"success": False, "message": "نوع رأی معتبر نیست."},
                status=400
            )
        messages.error(request, "نوع رأی معتبر نیست.")
        return redirect("forum:topic_list")

    new_value = form.cleaned_data["value"]

    try:
        with transaction.atomic():
            topic = get_object_or_404(
                Topic.objects.select_for_update(),
                id=topic_id,
                is_approved=True,
            )

            if topic.is_closed:
                return respond("این سؤال بسته شده است.", False, 403)

            if topic.author_id == request.user.id:
                return respond(
                    "نمی‌توانید به سؤال خودتان رأی بدهید.",
                    False,
                    403
                )

            vote, created = Vote.objects.get_or_create(
                user=request.user,
                topic=topic,
                defaults={"post": None, "value": new_value},
            )

            if created:
                Topic.objects.filter(pk=topic.pk).update(
                    score=F("score") + new_value
                )

                Notification.objects.create(
                    recipient=topic.author,
                    actor=request.user,
                    notification_type="new_vote",
                    topic=topic,
                )

                message = "رأی شما ثبت شد."

            else:
                topic.refresh_from_db(fields=["score"])
                return respond(
                    "شما قبلاً به این سؤال رأی داده‌اید و امکان تغییر آن وجود ندارد.",
                    False,
                    200,
                    topic.score
                )

            topic.refresh_from_db(fields=["score"])

        return respond(message, True, 200, topic.score)

    except IntegrityError:
        return respond("ثبت رأی انجام نشد.", False, 409)



@login_required
@require_POST
def vote_post(request, post_id):
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    def respond(message, success=True, status=200, score=None):
        if is_ajax:
            data = {"success": success, "message": message}
            if score is not None:
                data["score"] = score
            return JsonResponse(data, status=status)

        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)

        return redirect("forum:topic_detail", slug=topic.slug)

    form = VoteForm(request.POST)

    if not form.is_valid():
        if is_ajax:
            return JsonResponse(
                {"success": False, "message": "نوع رأی معتبر نیست."},
                status=400
            )

        messages.error(request, "نوع رأی معتبر نیست.")
        return redirect(
            request.META.get("HTTP_REFERER", "forum:topic_list")
        )

    new_value = form.cleaned_data["value"]

    try:
        with transaction.atomic():
            post = get_object_or_404(
                Post.objects.select_for_update().select_related(
                    "topic",
                    "author"
                ),
                id=post_id,
                is_approved=True,
                topic__is_approved=True,
            )

            topic = post.topic

            if topic.is_closed:
                return respond(
                    "این سؤال بسته شده است.",
                    False,
                    403
                )

            # پاسخ‌های تخصصی مدیریت مشمول رأی کاربران نیستند.
            if post.author.is_staff:
                return respond(
                    "پاسخ‌های تخصصی تیم مدیریت مشمول رأی کاربران نیستند.",
                    False,
                    403
                )

            if post.author_id == request.user.id:
                return respond(
                    "نمی‌توانید به پاسخ خودتان رأی بدهید.",
                    False,
                    403
                )

            vote, created = Vote.objects.get_or_create(
                user=request.user,
                post=post,
                defaults={
                    "topic": None,
                    "value": new_value
                },
            )

            if created:
                Post.objects.filter(pk=post.pk).update(
                    score=F("score") + new_value
                )

                Notification.objects.create(
                    recipient=post.author,
                    actor=request.user,
                    notification_type="new_vote",
                    topic=topic,
                )

                message = "رأی شما ثبت شد."

            else:
                post.refresh_from_db(fields=["score"])

                return respond(
                    "شما قبلاً به این پاسخ رأی داده‌اید و امکان تغییر آن وجود ندارد.",
                    False,
                    200,
                    post.score
                )

            post.refresh_from_db(fields=["score"])

        return respond(
            message,
            True,
            200,
            post.score
        )

    except IntegrityError:
        return respond(
            "ثبت رأی انجام نشد.",
            False,
            409
        )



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

        messages.success(request, "این پاسخ پذیرفته شد.")

    except IntegrityError:
        messages.error(request, "پذیرفتن پاسخ انجام نشد.")

    return redirect("forum:topic_detail", slug=topic.slug)