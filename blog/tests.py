from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from notifications.models import Notification

from .models import Article, BlogCategory


class BlogTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phone="09120000001", password="test-pass-123", full_name="کاربر"
        )
        self.staff = User.objects.create_user(
            phone="09120000002", password="test-pass-123", full_name="مدیر",
            is_staff=True, is_superuser=True,
        )
        self.category = BlogCategory.objects.create(title="python", slug="python")

    def write(self, user, title_en="Write"):
        self.client.force_login(user)
        return self.client.post(reverse("blog:create_article"), {
            "title": "مقاله", "title_en": title_en, "category": self.category.pk,
            "excerpt": "خلاصه", "content": "## تیتر\n\n<script>alert(1)</script>",
        })

    def test_user_article_waits_and_stays_private(self):
        self.write(self.user)
        article = Article.objects.get()
        self.assertEqual(article.status, "pending")
        self.assertNotEqual(article.slug, "write")
        self.assertTrue(Notification.objects.filter(recipient=self.staff).exists())

        url = reverse("blog:article_detail", args=[article.slug])
        self.assertContains(self.client.get(url), "پیش‌نمایش")
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_name_is_required(self):
        User.objects.filter(pk=self.user.pk).update(full_name="")
        self.user.refresh_from_db()
        response = self.write(self.user)
        self.assertContains(response, "نام و نام خانوادگی خود را در پروفایل")
        self.assertFalse(Article.objects.exists())

    def test_phone_is_not_a_name(self):
        User.objects.filter(pk=self.user.pk).update(full_name=self.user.phone)
        self.user.refresh_from_db()
        response = self.write(self.user)
        self.assertContains(response, "editor-name-warning")
        self.assertFalse(Article.objects.exists())

    def test_staff_article_is_published_and_safe(self):
        self.write(self.staff, "Hello")
        article = Article.objects.get()
        self.assertEqual(article.status, "published")

        response = self.client.get(reverse("blog:article_detail", args=[article.slug]))
        self.assertNotContains(response, "<script>alert")
        self.assertNotContains(response, self.staff.phone + "</")
        self.client.get(reverse("blog:article_detail", args=[article.slug]))
        article.refresh_from_db()
        self.assertEqual(article.views, 1)
        self.assertContains(self.client.get(reverse("blog:article_list"), {"q": "مقاله"}), article.slug)

    def test_admin_approval_notifies_author(self):
        self.write(self.user, "Django")
        article = Article.objects.get()
        self.client.force_login(self.staff)
        self.client.post(reverse("admin:blog_article_changelist"), {
            "action": "approve_articles", "_selected_action": [article.pk],
        })
        self.assertTrue(Notification.objects.filter(
            recipient=self.user, notification_type="article_approved"
        ).exists())

    def test_admin_can_add_article(self):
        self.client.force_login(self.staff)
        self.client.post(reverse("admin:blog_article_add"), {
            "title": "t", "title_en": "t", "slug": "t", "category": self.category.pk,
            "excerpt": "e", "content": "c", "status": "published",
        })
        self.assertIsNotNone(Article.objects.get().published_at)

    def test_rating_and_author_points(self):
        from forum.views import get_forum_sidebar_data

        self.write(self.user, "Rated")
        article = Article.objects.get()
        self.assertFalse(list(get_forum_sidebar_data()["leaderboard"]))

        article.status = "published"
        article.save()
        self.assertEqual(get_forum_sidebar_data()["leaderboard"][0].total_points, 3)

        url = reverse("blog:rate_article", args=[article.slug])
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(url, {"value": 5}).status_code, 403)

        self.client.force_login(self.staff)
        self.client.post(url, {"value": 2})
        result = self.client.post(url, {"value": 4}).json()
        self.assertEqual((result["average"], result["count"]), (4, 1))
        self.assertEqual(self.client.post(url, {"value": 9}).status_code, 400)

        page = self.client.get(reverse("blog:article_detail", args=[article.slug]))
        self.assertNotContains(page, "blog-detail-excerpt")
