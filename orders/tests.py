from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from books.models import Book, Category
from .models import Order


class PendingOrderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phone="09120000000", password="test-pass-123",
            full_name="Test User", address="Tehran", postal_code="1234567890",
        )
        self.client.force_login(self.user)
        category = Category.objects.create(name="Python")
        self.first, self.second = [
            Book.objects.create(
                category=category, title=title, author="a",
                description="d", price=100, stock=5,
            )
            for title in ("one", "two")
        ]
        self.add(self.first)
        self.client.post(reverse("create_order"))
        self.order = Order.objects.get()

    def add(self, book):
        self.client.post(reverse("cart_add", args=[book.id]), {"quantity": 1})

    def test_unchanged_cart_reuses_order(self):
        response = self.client.get(reverse("create_order"))
        self.assertRedirects(response, reverse("payment_page", args=[self.order.id]))

    def test_changed_cart_replaces_order(self):
        self.add(self.second)
        self.client.post(reverse("create_order"))
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "cancelled")
        self.assertEqual(Order.objects.get(status="pending").items.count(), 2)

    def test_stale_order_cannot_be_paid(self):
        self.add(self.second)
        response = self.client.post(reverse("payment_success", args=[self.order.id]))
        self.assertRedirects(
            response, reverse("create_order"), fetch_redirect_response=False
        )
        self.order.refresh_from_db()
        self.first.refresh_from_db()
        self.assertEqual(self.order.status, "pending")
        self.assertEqual(self.first.stock, 5)

    def test_matching_order_can_be_paid(self):
        self.client.post(reverse("payment_success", args=[self.order.id]))
        self.order.refresh_from_db()
        self.first.refresh_from_db()
        self.assertEqual(self.order.status, "paid")
        self.assertEqual(self.first.stock, 4)
