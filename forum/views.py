import uuid
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.text import slugify
from django.db import IntegrityError, transaction
from .forms import TopicSearchForm
from .models import Vote
from .models import Topic, Post, Report
from .forms import TopicForm, PostForm, VoteForm,ReportForm
from django.db.models import Q
from .models import Notification
from django.views.decorators.http import require_POST
# Create your views here.




def topic_list(request):
    """نمایش فهرست موضوعات انجمن"""

    # دریافت موضوعات همراه با اطلاعات دسته‌بندی و نویسنده
    topics = Topic.objects.select_related(
        "category", "author"
    ).order_by("-created_at")

    # صفحه‌بندی موضوعات؛ هر صفحه ۱۵ موضوع
    paginator = Paginator(topics, 15)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "forum/topic_list.html", {
    "page_obj": page_obj,
    "search_form": TopicSearchForm(),
    })


@login_required
def create_topic(request):
    """ایجاد موضوع جدید توسط کاربر واردشده"""

    if request.method == "POST":
        form = TopicForm(request.POST)

        if form.is_valid():
            # ذخیره موقت موضوع برای تعیین نویسنده و نامک
            topic = form.save(commit=False)
            topic.author = request.user

            # ساخت نامک یکتا از عنوان موضوع
            base_slug = slugify(topic.title, allow_unicode=True)
            if not base_slug:
                base_slug = "topic"

            topic.slug = f"{base_slug[:200]}-{uuid.uuid4().hex[:8]}"
            topic.save()

            messages.success(request, "موضوع شما با موفقیت ثبت شد.")
            return redirect("forum:topic_detail", slug=topic.slug)

    else:
        form = TopicForm()

    return render(request, "forum/create_topic.html", {
        "form": form,
    })


def topic_detail(request, slug):
    """نمایش جزئیات موضوع و پاسخ‌های تأییدشده آن"""

    # دریافت موضوع یا نمایش خطای 404
    topic = get_object_or_404(
        Topic.objects.select_related("category", "author"),
        slug=slug,
    )

    # دریافت پاسخ‌های تأییدشده و اطلاعات نویسندگان آن‌ها
    posts = (
        topic.posts.filter(
            is_approved=True,
            parent__isnull=True,
        )
        .select_related("author")
        .prefetch_related("replies__author", "votes")
        .order_by("created_at")
    )

    return render(request, "forum/topic_detail.html", {
        "topic": topic,
        "posts": posts,
        "reply_form": PostForm(),
    })




@login_required
def create_post(request, slug):
    """ثبت پاسخ جدید و ایجاد اعلان برای صاحب موضوع"""

    if request.method != "POST":
        return redirect("forum:topic_detail", slug=slug)

    topic = get_object_or_404(Topic, slug=slug)

    if topic.is_closed:
        messages.error(
            request,
            "این موضوع بسته شده و امکان پاسخ‌دادن ندارد."
        )
        return redirect("forum:topic_detail", slug=slug)

    form = PostForm(request.POST)

    if not form.is_valid():
        messages.error(request, "متن پاسخ معتبر نیست.")
        return redirect("forum:topic_detail", slug=slug)

    post = form.save(commit=False)
    post.topic = topic
    post.author = request.user

    # بررسی پاسخ والد
    parent_id = request.POST.get("parent_id")

    if parent_id:
        parent = get_object_or_404(
            Post,
            id=parent_id,
            topic=topic,
            is_approved=True,
        )
        post.parent = parent

    post.save()

    # تعیین گیرنده و نوع اعلان
    if post.parent:
        recipient = post.parent.author
        notification_type = "reply_to_reply"
    else:
        recipient = topic.author
        notification_type = "new_reply"

    # جلوگیری از اعلان به خود کاربر
    if recipient != request.user:
        Notification.objects.create(
            recipient=recipient,
            actor=request.user,
            notification_type=notification_type,
            topic=topic,
            post=post,
        )

    messages.success(request, "پاسخ شما با موفقیت ثبت شد.")

    return redirect("forum:topic_detail", slug=slug)




@login_required
def vote_post(request, post_id):
    """ثبت یا تغییر رأی کاربر به یک پاسخ و ایجاد اعلان"""

    # رأی‌دهی فقط از طریق درخواست POST مجاز است
    if request.method != "POST":
        return redirect("forum:topic_list")

    # دریافت پاسخ و موضوع مربوط به آن
    post = get_object_or_404(
        Post.objects.select_related("topic"),
        id=post_id,
        is_approved=True,
    )

    # جلوگیری از رأی‌دهی در موضوعات بسته‌شده
    if post.topic.is_closed:
        messages.error(request, "این موضوع بسته شده است.")
        return redirect("forum:topic_detail", slug=post.topic.slug)

    # جلوگیری از رأی‌دادن کاربر به پاسخ خودش
    if post.author == request.user:
        messages.error(request, "نمی‌توانید به پاسخ خودتان رأی بدهید.")
        return redirect("forum:topic_detail", slug=post.topic.slug)

    # اعتبارسنجی مقدار رأی
    form = VoteForm(request.POST)

    if form.is_valid():
        try:
            # ثبت رأی جدید یا به‌روزرسانی رأی قبلی
            with transaction.atomic():
                vote, created = Vote.objects.update_or_create(
                    user=request.user,
                    post=post,
                    defaults={
                        "value": form.cleaned_data["value"]
                    },
                )

                # فقط برای رأی اول اعلان ارسال می‌شود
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

    else:
        messages.error(request, "نوع رأی معتبر نیست.")

    return redirect("forum:topic_detail", slug=post.topic.slug)



def search_topics(request):
    """جست‌وجوی موضوعات بر اساس عنوان و متن"""

    form = TopicSearchForm(request.GET or None)
    topics = Topic.objects.select_related("category", "author")

    if form.is_valid():
        query = form.cleaned_data["query"]

        if query:
            topics = topics.filter(
                Q(title__icontains=query) |
                Q(content__icontains=query)
            )

    # نمایش جدیدترین موضوعات در ابتدای نتایج
    topics = topics.order_by("-created_at")

    paginator = Paginator(topics, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "forum/topic_list.html", {
        "page_obj": page_obj,
        "search_form": form,
    })




@login_required
def create_report(request):
    """ثبت گزارش تخلف برای یک موضوع یا پاسخ"""

    # ثبت گزارش فقط با درخواست POST
    if request.method != "POST":
        return redirect("forum:topic_list")

    topic_id = request.POST.get("topic_id")
    post_id = request.POST.get("post_id")

    # باید دقیقاً یکی از دو شناسه ارسال شود
    if bool(topic_id) == bool(post_id):
        messages.error(request, "هدف گزارش معتبر نیست.")
        return redirect("forum:topic_list")

    # دریافت محتوای موردنظر برای گزارش
    if topic_id:
        target_topic = get_object_or_404(Topic, id=topic_id)
        target_post = None
        redirect_topic = target_topic
    else:
        target_post = get_object_or_404(
            Post.objects.select_related("topic"),
            id=post_id,
        )
        target_topic = None
        redirect_topic = target_post.topic

    # اعتبارسنجی اطلاعات فرم
    form = ReportForm(request.POST)

    if not form.is_valid():
        messages.error(request, "اطلاعات گزارش معتبر نیست.")
        return redirect(
            "forum:topic_detail",
            slug=redirect_topic.slug,
        )

    # جلوگیری از گزارش تکراری توسط یک کاربر
    duplicate_report = Report.objects.filter(
        reporter=request.user,
        topic=target_topic,
        post=target_post,
    ).exists()

    if duplicate_report:
        messages.warning(request, "شما قبلاً این محتوا را گزارش کرده‌اید.")
        return redirect(
            "forum:topic_detail",
            slug=redirect_topic.slug,
        )

    # ذخیره گزارش جدید
    report = form.save(commit=False)
    report.reporter = request.user
    report.topic = target_topic
    report.post = target_post
    report.save()

    messages.success(request, "گزارش شما با موفقیت ثبت شد.")

    return redirect(
        "forum:topic_detail",
        slug=redirect_topic.slug,
    )



@login_required
def mark_notification_read(request, notification_id):
    """علامت‌گذاری اعلان متعلق به کاربر به‌عنوان خوانده‌شده"""

    if request.method != "POST":
        return redirect("forum:topic_list")

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user,
    )

    notification.is_read = True
    notification.save(update_fields=["is_read"])

    # انتقال کاربر به موضوع مرتبط با اعلان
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
    """پذیرفتن پاسخ توسط نویسنده موضوع"""

    post = get_object_or_404(
        Post.objects.select_related("topic", "author"),
        id=post_id,
        is_approved=True,
        parent__isnull=True,
    )

    topic = post.topic

    # فقط نویسنده موضوع اجازه انتخاب پاسخ صحیح را دارد
    if topic.author_id != request.user.id:
        messages.error(request, "فقط نویسنده موضوع می‌تواند پاسخ را بپذیرد.")
        return redirect("forum:topic_detail", slug=topic.slug)

    if topic.is_closed:
        messages.error(request, "موضوع بسته شده است.")
        return redirect("forum:topic_detail", slug=topic.slug)

    # ثبت پاسخ پذیرفته‌شده و وضعیت حل‌شدن موضوع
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

            # اعلان به نویسنده پاسخ پذیرفته‌شده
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