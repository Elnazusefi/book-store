from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Author, Category, Edition, Publisher, Work

from .models import WishlistItem


class WishlistTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="reader@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="رمان", slug="novel")
        author = Author.objects.create(name="نویسنده نمونه", slug="sample-author")
        self.work = Work.objects.create(
            title_fa="کتاب نمونه",
            slug="sample-book",
            author=author,
            category=category,
            description="معرفی کتاب نمونه",
        )
        publisher = Publisher.objects.create(name="نشر نمونه", slug="sample-publisher")
        self.edition = Edition.objects.create(
            book_code="9998", work=self.work, isbn="9780000009998",
            pages=120, publish_year_sh=1405, publish_year_ad=2026,
            publisher=publisher, price=180000, stock=3,
        )
        WishlistItem.objects.create(user=self.user, edition=self.edition)
        self.client.force_login(self.user)

    def test_wishlist_item_has_a_readable_persian_label(self):
        item = WishlistItem.objects.select_related("user", "edition__work").get()

        self.assertEqual(str(item), "کتاب نمونه — reader@example.com")

    def test_standalone_wishlist_page_is_removed(self):
        self.assertEqual(self.client.get("/wishlist/").status_code, 404)

    def test_profile_library_book_links_to_work_detail(self):
        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, f"{self.work.get_absolute_url()}#edition-{self.edition.book_code}")
        self.assertContains(response, self.work.title_fa)

    def test_removing_last_book_returns_to_empty_profile_library(self):
        response = self.client.post(reverse("wishlist:toggle", args=[self.edition.id]), follow=True)

        self.assertRedirects(response, reverse("accounts:profile", fragment="library"))
        self.assertContains(response, "کتابخانه شما خالی است")
        self.assertContains(response, f'href="{reverse("catalog:list")}" class="btn-primary mt-5">کشف کتاب‌ها</a>')

    def test_ajax_toggle_removes_and_adds_book_with_requested_messages(self):
        url = reverse("wishlist:toggle", args=[self.edition.id])

        removed = self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertJSONEqual(removed.content, {
            "is_wishlisted": False,
            "message": "کتاب با موفقیت از قفسه شما حذف شد",
        })
        self.assertFalse(WishlistItem.objects.filter(user=self.user, edition=self.edition).exists())

        added = self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertJSONEqual(added.content, {
            "is_wishlisted": True,
            "message": "کتاب با موفقیت به قفسه شما اضافه شد",
        })
        self.assertTrue(WishlistItem.objects.filter(user=self.user, edition=self.edition).exists())
