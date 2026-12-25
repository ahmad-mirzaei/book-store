from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import (
    Count,
    Sum,
    Value,
    IntegerField,
    OuterRef,
    Subquery,
    Q,
    F,
    ExpressionWrapper,
)
from django.urls import reverse
from django.db.models.functions import Coalesce
from django.http import Http404, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from .forms import TopicForm, PostForm, VoteForm, TopicSearchForm
from .models import Topic, Post, Vote, Notification

from django.contrib.auth import get_user_model
from blog.models import Article
from exercises.models import ExerciseSubmission
from notifications.services import create_notification, notify_staff

User = get_user_model()



# =====================================================
# ابزارهای مشترک انجمن
# =====================================================

def is_admin(user):
    """تشخیص مدیر و سوپرادمین"""
    return user.is_authenticated and (
        user.is_staff or user.is_superuser
    )



def get_forum_sidebar_data():
    """
    محاسبه جدول ۱۰ عضو برتر و آمار انجمن.

    امتیاز تمرین‌های تأییدشده نیز به امتیاز کلی اضافه می‌شود.
    مدیران در رقابت امتیازی شرکت نمی‌کنند.
    رأی مدیران به محتوای اعضای عادی همچنان محاسبه می‌شود.
    """


    # -------------------------------------------------
    # امتیاز سؤال‌های تأییدشده اعضای عادی
    # -------------------------------------------------

    topic_points = Topic.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
    ).order_by().values(
        "author"
    ).annotate(
        total=Count("id")
    ).values("total")

    # -------------------------------------------------
    # امتیاز پاسخ‌های تأییدشده اعضای عادی
    # -------------------------------------------------

    post_points = Post.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
    ).order_by().values(
        "author"
    ).annotate(
        total=Count("id")
    ).values("total")

    # -------------------------------------------------
    # امتیاز پاسخ‌های پذیرفته‌شده
    # -------------------------------------------------

    accepted_points = Post.objects.filter(
        author=OuterRef("pk"),
        is_approved=True,
        is_accepted=True,
    ).order_by().values(
        "author"
    ).annotate(
        total=Count("id")
    ).values("total")

    # -------------------------------------------------
    # امتیاز رأی‌های دریافتی سؤال‌ها
    # -------------------------------------------------

    topic_likes = Vote.objects.filter(
        topic__author=OuterRef("pk"),
        topic__is_approved=True,
    ).order_by().values(
        "topic__author"
    ).annotate(
        total=Sum("value")
    ).values("total")

    # -------------------------------------------------
    # امتیاز رأی‌های دریافتی پاسخ‌ها
    # -------------------------------------------------

    post_likes = Vote.objects.filter(
        post__author=OuterRef("pk"),
        post__is_approved=True,
    ).order_by().values(
        "post__author"
    ).annotate(
        total=Sum("value")
    ).values("total")

    # -------------------------------------------------
    # امتیاز تمرین‌های تأییدشده
    # استفاده از awarded_points ذخیره‌شده
    # -------------------------------------------------

    exercise_points = ExerciseSubmission.objects.filter(
        user=OuterRef("pk"),
        status="approved",
    ).order_by().values(
        "user"
    ).annotate(
        total=Sum("awarded_points")
    ).values("total")

    # هر مقاله‌ی تأییدشده ۳ امتیاز دارد
    article_points = Article.objects.filter(
        author=OuterRef("pk"),
        status=Article.Status.PUBLISHED,
    ).order_by().values(
        "author"
    ).annotate(
        total=Count("id") * 3
    ).values("total")

    # -------------------------------------------------
    # جدول ۱۰ عضو برتر
    # -------------------------------------------------

    leaderboard = User.objects.filter(
        is_staff=False,
        is_superuser=False,
    ).annotate(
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
        article_points=Coalesce(
            Subquery(article_points),
            Value(0),
            output_field=IntegerField(),
        ),
        exercise_points=Coalesce(
            Subquery(exercise_points),
            Value(0),
            output_field=IntegerField(),
        ),
    ).annotate(
        total_points=ExpressionWrapper(
            F("topic_points")
            + F("post_points") * 2
            + F("accepted_points") * 3
            + F("topic_likes")
            + F("post_likes")
            + F("exercise_points")
            + F("article_points"),
            output_field=IntegerField(),
        )
    ).filter(
        total_points__gt=0
    ).order_by(
        "-total_points",
        "id",
    )[:10]

    # -------------------------------------------------
    # آمار انجمن، بدون فعالیت مدیران
    # -------------------------------------------------

    stats = {
        "total_topics": Topic.objects.filter(
            is_approved=True,
            author__is_staff=False,
            author__is_superuser=False,
        ).count(),

        "total_posts": Post.objects.filter(
            is_approved=True,
            author__is_staff=False,
            author__is_superuser=False,
        ).count(),

        "total_accepted_posts": Post.objects.filter(
            is_approved=True,
            is_accepted=True,
            author__is_staff=False,
            author__is_superuser=False,
        ).count(),

        "total_users": User.objects.filter(
            is_staff=False,
            is_superuser=False,
        ).count(),
    }

    return {
        "leaderboard": leaderboard,
        "stats": stats,
    }


# =====================================================
# فهرست موضوعات انجمن
# =====================================================

def topic_list(request):
    """نمایش فهرست موضوعات، ۱۰ عضو برتر و آمار انجمن"""

    topics = Topic.objects.filter(
        is_approved=True
    ).select_related(
        "category",
        "author",
    ).annotate(
        reply_count=Count(
            "posts",
            filter=Q(posts__is_approved=True)
        )
    ).order_by(
        "-created_at"
    )

    paginator = Paginator(topics, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    sidebar_data = get_forum_sidebar_data()
    leaderboard = sidebar_data["leaderboard"]
    stats = sidebar_data["stats"]

    return render(request, "forum/topic_list.html", {
        "page_obj": page_obj,
        "search_form": TopicSearchForm(),
        "leaderboard": leaderboard,
        "stats": stats,
    })


# =====================================================
# ایجاد سؤال
# =====================================================


@login_required
def create_topic(request):
    """ایجاد موضوع جدید توسط کاربر"""

    if request.method == "POST":
        form = TopicForm(request.POST)

        if form.is_valid():
            topic = form.save(commit=False)
            topic.author = request.user
            topic.is_approved = is_admin(request.user)
            topic.save()

            if not is_admin(request.user):
                notify_staff(
                    title="سؤال جدید در انتظار تأیید",
                    message=f"سؤال «{topic.title}» منتظر تأیید است.",
                    notification_type="forum_topic_pending",
                    target_url=reverse(
                        "admin:forum_topic_change",
                        args=[topic.pk]
                    ),
                )

            topic_url = reverse(
                "forum:topic_detail",
                kwargs={"slug": topic.slug}
            )

            success_message = (
                "سؤال شما ثبت شد و پس از تأیید مدیر "
                "در انجمن نمایش داده می‌شود."
            )

            if topic.is_approved:
                success_message = "سؤال شما منتشر شد."

            # پاسخ AJAX
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({
                    "success": True,
                    "message": success_message,
                    "topic_url": topic_url,
                })

            # رفتار عادی فرم
            messages.success(request, success_message)

            return redirect(
                "forum:topic_detail",
                slug=topic.slug
            )

        # ارسال خطاهای اعتبارسنجی به AJAX
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":

            errors = {
                field: [str(error) for error in field_errors]
                for field, field_errors in form.errors.items()
                if field != "__all__"
            }

            non_field_errors = [
                str(error)
                for error in form.non_field_errors()
            ]

            return JsonResponse({
                "success": False,
                "errors": errors,
                "message": " ".join(non_field_errors),
            }, status=400)

    else:
        form = TopicForm()

    return render(request, "forum/create_topic.html", {
        "form": form,
    })


# =====================================================
# جزئیات سؤال
# =====================================================

def topic_detail(request, slug, reply_form=None):
    """نمایش جزئیات سؤال، پاسخ‌ها، رتبه‌بندی و آمار انجمن"""

    topic = get_object_or_404(
        Topic.objects.select_related(
            "category",
            "author",
        ),
        slug=slug,
    )

    if not topic.is_approved:
        if not request.user.is_authenticated:
            raise Http404

        if request.user != topic.author and not is_admin(request.user):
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
    posts_page = paginator.get_page(
        request.GET.get("posts_page")
    )

    sidebar_data = get_forum_sidebar_data()
    leaderboard = sidebar_data["leaderboard"]
    stats = sidebar_data["stats"]

    return render(request, "forum/topic_detail.html", {
        "topic": topic,
        "posts": posts_page,
        "posts_page": posts_page,
        "reply_form": (
            reply_form
            if reply_form is not None
            else PostForm()
        ),
        "leaderboard": leaderboard,
        "stats": stats,
        "reply_form_invalid": (
            reply_form is not None and not reply_form.is_valid()
        ),
    })


# =====================================================
# ایجاد پاسخ
# =====================================================

@login_required
def create_post(request, slug):
    """ثبت پاسخ با پشتیبانی از AJAX و ارسال معمولی فرم"""

    if request.method != "POST":
        return redirect(
            "forum:topic_detail",
            slug=slug
        )

    is_ajax = (
        request.headers.get("X-Requested-With")
        == "XMLHttpRequest"
    )

    topic = get_object_or_404(
        Topic,
        slug=slug
    )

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
        return redirect(
            "forum:topic_detail",
            slug=slug
        )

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
        return redirect(
            "forum:topic_detail",
            slug=slug
        )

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

        return topic_detail(
            request,
            slug,
            reply_form=form
        )

    post = form.save(commit=False)
    post.topic = topic
    post.author = request.user

    # پاسخ مدیران با توجه به وضعیت مدیریتی تأیید می‌شود.
    post.is_approved = is_admin(request.user)

    post.save()

    if not post.is_approved:
        # پاسخ عضو عادی: مدیر باید تأیید کند
        notify_staff(
            title="پاسخ جدید در انتظار تأیید",
            message=f"پاسخی برای «{topic.title}» منتظر تأیید است.",
            notification_type="forum_post_pending",
            target_url=reverse(
                "admin:forum_post_change",
                args=[post.pk]
            ),
        )
    elif topic.author_id != post.author_id:
        # پاسخ مدیر فوراً منتشر می‌شود: صاحب سؤال باخبر شود
        create_notification(
            recipient=topic.author,
            title="پاسخ جدید برای سؤال شما",
            message=f"برای سؤال «{topic.title}» پاسخ جدیدی ثبت شد.",
            notification_type="forum_new_reply",
            target_url=reverse(
                "forum:topic_detail",
                kwargs={"slug": topic.slug}
            ),
        )

    if post.is_approved:
        success_message = (
            "پاسخ شما با موفقیت در انجمن منتشر شد."
        )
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

    messages.success(
        request,
        success_message
    )

    return redirect(
        "forum:topic_detail",
        slug=slug
    )


# =====================================================
# رأی به سؤال
# =====================================================

@login_required
@require_POST
def vote_topic(request, topic_id):
    """ثبت رأی مثبت یا منفی برای سؤال اعضا"""

    is_ajax = (
        request.headers.get("X-Requested-With")
        == "XMLHttpRequest"
    )

    def respond(message, success=True, status=200, score=None):

        if is_ajax:
            data = {
                "success": success,
                "message": message,
            }

            if score is not None:
                data["score"] = score

            return JsonResponse(
                data,
                status=status
            )

        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)

        return redirect(
            "forum:topic_detail",
            slug=topic.slug
        )

    form = VoteForm(request.POST)

    if not form.is_valid():

        if is_ajax:
            return JsonResponse({
                "success": False,
                "message": "نوع رأی معتبر نیست.",
            }, status=400)

        messages.error(
            request,
            "نوع رأی معتبر نیست."
        )

        return redirect("forum:topic_list")

    new_value = form.cleaned_data["value"]

    try:
        with transaction.atomic():

            topic = get_object_or_404(
                Topic.objects.select_for_update().select_related(
                    "author"
                ),
                id=topic_id,
                is_approved=True,
            )

            if topic.is_closed:
                return respond(
                    "این سؤال بسته شده است.",
                    False,
                    403
                )

            # محتوای مدیران مشمول رأی نیست.
            if is_admin(topic.author):
                return respond(
                    "امکان رأی‌دادن به سؤال‌های مدیران وجود ندارد.",
                    False,
                    403
                )

            if topic.author_id == request.user.id:
                return respond(
                    "نمی‌توانید به سؤال خودتان رأی بدهید.",
                    False,
                    403
                )

            vote, created = Vote.objects.get_or_create(
                user=request.user,
                topic=topic,
                defaults={
                    "post": None,
                    "value": new_value,
                },
            )

            if not created:
                topic.refresh_from_db(
                    fields=["score"]
                )

                return respond(
                    "شما قبلاً به این سؤال رأی داده‌اید و امکان تغییر آن وجود ندارد.",
                    False,
                    200,
                    topic.score
                )

            # رأی ادمین نیز برای عضو ثبت و محاسبه می‌شود.
            Topic.objects.filter(
                pk=topic.pk
            ).update(
                score=F("score") + new_value
            )

            create_notification(
                recipient=topic.author,
                title="رأی جدید",
                message=f"به مطلب شما در موضوع «{topic.title}» رأی داده شد.",
                notification_type="forum_vote",
                target_url=reverse(
                    "forum:topic_detail",
                    kwargs={"slug": topic.slug}
                ),
            )

            topic.refresh_from_db(
                fields=["score"]
            )

        return respond(
            "رأی شما ثبت شد.",
            True,
            200,
            topic.score
        )

    except IntegrityError:
        return respond(
            "ثبت رأی انجام نشد.",
            False,
            409
        )


# =====================================================
# رأی به پاسخ
# =====================================================

@login_required
@require_POST
def vote_post(request, post_id):
    """ثبت رأی مثبت یا منفی برای پاسخ اعضا"""

    is_ajax = (
        request.headers.get("X-Requested-With")
        == "XMLHttpRequest"
    )

    def respond(message, success=True, status=200, score=None):

        if is_ajax:
            data = {
                "success": success,
                "message": message,
            }

            if score is not None:
                data["score"] = score

            return JsonResponse(
                data,
                status=status
            )

        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)

        return redirect(
            "forum:topic_detail",
            slug=topic.slug
        )

    form = VoteForm(request.POST)

    if not form.is_valid():

        if is_ajax:
            return JsonResponse({
                "success": False,
                "message": "نوع رأی معتبر نیست.",
            }, status=400)

        messages.error(
            request,
            "نوع رأی معتبر نیست."
        )

        return redirect(
            request.META.get(
                "HTTP_REFERER",
                "forum:topic_list"
            )
        )

    new_value = form.cleaned_data["value"]

    try:
        with transaction.atomic():

            post = get_object_or_404(
                Post.objects.select_for_update().select_related(
                    "topic",
                    "author",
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

            # پاسخ مدیران مشمول رأی نیست.
            if is_admin(post.author):
                return respond(
                    "امکان رأی‌دادن به پاسخ‌های مدیران وجود ندارد.",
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
                    "value": new_value,
                },
            )

            if not created:
                post.refresh_from_db(
                    fields=["score"]
                )

                return respond(
                    "شما قبلاً به این پاسخ رأی داده‌اید و امکان تغییر آن وجود ندارد.",
                    False,
                    200,
                    post.score
                )

            # رأی ادمین نیز برای عضو ثبت و محاسبه می‌شود.
            Post.objects.filter(
                pk=post.pk
            ).update(
                score=F("score") + new_value
            )

            create_notification(
                recipient=post.author,
                title="رأی جدید",
                message=f"به مطلب شما در موضوع «{topic.title}» رأی داده شد.",
                notification_type="forum_vote",
                target_url=reverse(
                    "forum:topic_detail",
                    kwargs={"slug": topic.slug}
                ),
            )

            post.refresh_from_db(
                fields=["score"]
            )

        return respond(
            "رأی شما ثبت شد.",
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


# =====================================================
# جست‌وجوی موضوعات
# =====================================================

def search_topics(request):
    """جست‌وجوی موضوعات تأییدشده"""

    form = TopicSearchForm(
        request.GET or None
    )

    topics = Topic.objects.filter(
        is_approved=True
    ).select_related(
        "category",
        "author",
    ).annotate(
        reply_count=Count(
            "posts",
            filter=Q(posts__is_approved=True)
        )
    )

    if form.is_valid():

        query = form.cleaned_data["query"]

        if query:
            topics = topics.filter(
                Q(title__icontains=query)
                | Q(content__icontains=query)
            )

    topics = topics.order_by(
        "-created_at"
    )

    paginator = Paginator(
        topics,
        15
    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    return render(request, "forum/topic_list.html", {
        "page_obj": page_obj,
        "search_form": form,
        **get_forum_sidebar_data(),
    })


# =====================================================
# علامت‌گذاری اعلان به‌عنوان خوانده‌شده
# =====================================================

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

    notification.save(
        update_fields=["is_read"]
    )

    if notification.topic:
        return redirect(
            "forum:topic_detail",
            slug=notification.topic.slug
        )

    if notification.post:
        return redirect(
            "forum:topic_detail",
            slug=notification.post.topic.slug
        )

    return redirect("forum:topic_list")


# =====================================================
# پذیرفتن پاسخ
# =====================================================

@login_required
@require_POST
def accept_post(request, post_id):
    """پذیرفتن پاسخ توسط نویسنده سؤال"""

    post = get_object_or_404(
        Post.objects.select_related(
            "topic",
            "author",
        ),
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

        return redirect(
            "forum:topic_detail",
            slug=topic.slug
        )

    if topic.is_closed or topic.is_solved:
        messages.error(
            request,
            "این موضوع بسته یا حل‌شده است."
        )

        return redirect(
            "forum:topic_detail",
            slug=topic.slug
        )

    try:
        with transaction.atomic():

            Post.objects.filter(
                topic=topic,
                is_accepted=True,
            ).update(
                is_accepted=False
            )

            post.is_accepted = True

            post.save(
                update_fields=["is_accepted"]
            )

            topic.is_solved = True

            topic.save(
                update_fields=["is_solved"]
            )

            if post.author_id != request.user.id:
                create_notification(
                    recipient=post.author,
                    title="پاسخ شما پذیرفته شد",
                    message=f"پاسخ شما در موضوع «{topic.title}» پذیرفته شد.",
                    notification_type="forum_answer_accepted",
                    target_url=reverse(
                        "forum:topic_detail",
                        kwargs={"slug": topic.slug}
                    ),
                )

        messages.success(
            request,
            "این پاسخ پذیرفته شد."
        )

    except IntegrityError:
        messages.error(
            request,
            "پذیرفتن پاسخ انجام نشد."
        )

    return redirect(
        "forum:topic_detail",
        slug=topic.slug
    )