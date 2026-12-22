from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from notifications.models import Notification
from .models import Ticket


class TicketReplyTests(TestCase):
    def test_user_reply_notifies_staff(self):
        user = User.objects.create_user(
            phone="09120000001", password="test-pass-123", full_name="user"
        )
        staff = User.objects.create_user(
            phone="09120000002", password="test-pass-123",
            full_name="staff", is_staff=True,
        )
        ticket = Ticket.objects.create(
            user=user, subject="help", category=Ticket.Category.values[0]
        )
        self.client.force_login(user)
        self.client.post(
            reverse("support:ticket_detail", args=[ticket.ticket_number]),
            {"message": "new message"},
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=staff, notification_type="ticket_reply"
            ).exists()
        )
