from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from notifications.models import Notification
from .models import Category, Post, Topic


class ForumTests(TestCase):
    def setUp(self):
        self.asker = User.objects.create_user(
            phone="09120000001", password="test-pass-123", full_name="asker"
        )
        self.helper = User.objects.create_user(
            phone="09120000002", password="test-pass-123", full_name="helper"
        )
        category = Category.objects.create(name="Python")
        self.topic = Topic.objects.create(
            author=self.asker, category=category, title="python question",
            content="c" * 50, is_approved=True,
        )
        self.post = Post.objects.create(
            author=self.helper, topic=self.topic,
            content="a" * 50, is_approved=True,
        )

    def test_vote_and_accept_notify_site_bell(self):
        self.client.force_login(self.asker)
        self.client.post(reverse("forum:vote_post", args=[self.post.id]), {"value": 1})
        self.client.post(reverse("forum:accept_post", args=[self.post.id]))
        types = Notification.objects.filter(recipient=self.helper)
        self.assertEqual(
            set(types.values_list("notification_type", flat=True)),
            {"forum_vote", "forum_answer_accepted"},
        )

    def test_search_keeps_query_and_reply_count(self):
        for _ in range(16):
            Topic.objects.create(
                author=self.asker, category=self.topic.category,
                title="python extra", content="c" * 50, is_approved=True,
            )
        response = self.client.get(
            reverse("forum:search_topics"), {"query": "python"}
        )
        self.assertContains(response, "?page=2&query=python")
        self.assertTrue(
            all(hasattr(t, "reply_count") for t in response.context["page_obj"])
        )
