
from django.contrib.auth import get_user_model
from django.db.models import Sum, F, Q, Count
from django.utils import timezone

from books.models import Book, BookReview
from orders.models import Order
from forum.models import Topic, Post
from notifications.models import Notification


User = get_user_model()


def dashboard_callback(request, context):

    # ==================================================
    # آمار سفارش‌ها
    # ==================================================

    orders = Order.objects.all()

    order_stats = orders.aggregate(
        total=Count("id"),
        paid=Count("id", filter=Q(status="paid")),
        pending=Count("id", filter=Q(status="pending")),
        cancelled=Count("id", filter=Q(status="cancelled")),
    )

    total_sales = orders.filter(
        status="paid"
    ).aggregate(
        total=Sum(F("items__price") * F("items__quantity"))
    )["total"] or 0

    # ==================================================
    # آمار کتاب‌ها
    # ==================================================

    book_stats = Book.objects.aggregate(
        total=Count("id"),
        active=Count("id", filter=Q(is_active=True)),
        out_of_stock=Count("id", filter=Q(stock=0)),
    )

    # ==================================================
    # آمار کاربران
    # ==================================================

    total_users = User.objects.count()

    # ==================================================
    # آمار انجمن
    # ==================================================

    total_topics = Topic.objects.count()
    total_posts = Post.objects.count()

    active_forum_users = User.objects.filter(
        is_active=True
    ).filter(
        Q(forum_topics__isnull=False) |
        Q(forum_posts__isnull=False)
    ).distinct().count()

    # ==================================================
    # محتوای نیازمند بررسی
    # ==================================================

    pending_reviews = BookReview.objects.filter(
        is_approved=False
    ).count()

    pending_topics = Topic.objects.filter(
        is_approved=False
    ).count()

    # ==================================================
    # آمار اعلان‌ها
    # ==================================================

    notifications = Notification.objects.all()

    notification_stats = notifications.aggregate(
        total=Count("id"),
        unread=Count("id", filter=Q(is_read=False)),
        read=Count("id", filter=Q(is_read=True)),
        today=Count(
            "id",
            filter=Q(created_at__date=timezone.localdate())
        ),
    )

    # ==================================================
    # آخرین سفارش‌ها
    # ==================================================

    recent_orders = list(
        orders.prefetch_related("items")
        .order_by("-created_at")[:8]
    )

    for order in recent_orders:
        order.total_amount = order.get_total_price()

    # ==================================================
    # آخرین اعلان‌ها
    # ==================================================

    recent_notifications = (
        notifications
        .select_related("recipient")
        .order_by("-created_at")[:5]
    )

    # ==================================================
    # ارسال اطلاعات به قالب
    # ==================================================

    context.update({

        # سفارش‌ها
        "total_sales": total_sales,
        "total_orders": order_stats["total"],
        "paid_orders_count": order_stats["paid"],
        "pending_orders_count": order_stats["pending"],
        "cancelled_orders_count": order_stats["cancelled"],

        # کتاب‌ها
        "total_books": book_stats["total"],
        "active_books": book_stats["active"],
        "out_of_stock": book_stats["out_of_stock"],

        # کاربران
        "total_users": total_users,

        # انجمن
        "total_topics": total_topics,
        "total_posts": total_posts,
        "active_forum_users": active_forum_users,

        # محتوای تأییدنشده
        "pending_reviews": pending_reviews,
        "pending_topics": pending_topics,

        # اعلان‌ها
        "total_notifications": notification_stats["total"],
        "unread_notifications": notification_stats["unread"],
        "read_notifications": notification_stats["read"],
        "today_notifications": notification_stats["today"],
        "recent_notifications": recent_notifications,

        # آخرین سفارش‌ها
        "recent_orders": recent_orders,
    })

    return context


# =========================================
# داده‌های داشبورد جدید
# =========================================
from datetime import timedelta

import jdatetime
from django.urls import reverse

from config import admin_badges

_base_callback = dashboard_callback


def _money(value):
    return f"{value or 0:,.0f}"


def dashboard_callback(request, context):
    context = _base_callback(request, context)
    user = request.user
    can_orders = user.has_perm("orders.view_order")

    # فروش ۱۴ روز اخیر (بر اساس تاریخ ثبت سفارش‌های پرداخت‌شده)
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    totals = dict.fromkeys(days, 0)
    paid = Order.objects.filter(
        status="paid", created_at__date__gte=days[0]
    ).prefetch_related("items")
    for order in paid:
        day = timezone.localtime(order.created_at).date()
        if day in totals:
            totals[day] += order.get_total_price()
    peak = max(totals.values()) or 1

    # کارهای در انتظار: فقط بخش‌هایی که کاربر اجازه‌ی دیدنشان را دارد
    tasks = []
    for title, icon, perm, url, badge in (
        ("نظرهای کتاب", "rate_review", "books.view_bookreview", "books_bookreview", admin_badges.pending_reviews),
        ("پرسش‌های انجمن", "forum", "forum.view_topic", "forum_topic", admin_badges.pending_topics),
        ("پاسخ‌های انجمن", "question_answer", "forum.view_post", "forum_post", admin_badges.pending_posts),
        ("مقالات", "article", "blog.view_article", "blog_article", admin_badges.pending_articles),
        ("پاسخ تمرین‌ها", "assignment", "exercises.view_exercisesubmission", "exercises_exercisesubmission", admin_badges.pending_submissions),
        ("تیکت‌های جدید", "support_agent", "support.view_ticket", "support_ticket", admin_badges.new_tickets),
    ):
        if user.has_perm(perm):
            tasks.append({
                "title": title,
                "icon": icon,
                "url": reverse(f"admin:{url}_changelist"),
                "count": badge(request) or 0,
            })

    for order in context["recent_orders"]:
        order.amount_text = _money(order.total_amount)

    context.update({
        "can_orders": can_orders,
        "sales_text": _money(context["total_sales"]),
        "period_text": _money(sum(totals.values())),
        "chart": [
            {
                "label": jdatetime.date.fromgregorian(date=day).strftime("%m/%d"),
                "amount": _money(value),
                "height": round(float(value) / float(peak) * 100),
            }
            for day, value in totals.items()
        ],
        "tasks": tasks,
    })
    return context
