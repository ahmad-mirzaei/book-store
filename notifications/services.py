
from django.contrib.auth import get_user_model
from django.db.models import Q

from .models import Notification


User = get_user_model()


def create_notification(
    recipient,
    title,
    message,
    notification_type,
    target_url=''
):
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        notification_type=notification_type,
        target_url=target_url,
    )


def notify_staff(
    title,
    message,
    notification_type,
    target_url=''
):
    staff_users = User.objects.filter(
        Q(is_staff=True) | Q(is_superuser=True),
        is_active=True
    ).distinct()

    notifications = [
        Notification(
            recipient=user,
            title=title,
            message=message,
            notification_type=notification_type,
            target_url=target_url,
        )
        for user in staff_users
    ]

    return Notification.objects.bulk_create(notifications)
