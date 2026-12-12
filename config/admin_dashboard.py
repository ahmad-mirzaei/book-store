
from django.contrib.auth import get_user_model
from django.db.models import Sum, F, Q, Count

from books.models import Book, BookReview
from orders.models import Order
from forum.models import Topic, Post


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
    # آخرین سفارش‌ها
    # ==================================================

    recent_orders = list(
        orders.prefetch_related("items")
        .order_by("-created_at")[:8]
    )

    for order in recent_orders:
        order.total_amount = order.get_total_price()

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

        # آخرین سفارش‌ها
        "recent_orders": recent_orders,
    })

    return context
