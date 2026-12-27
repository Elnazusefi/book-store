from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Author, Category, Edition, Publisher, Work

from .models import WishlistItem


class WishlistShelfTests(TestCase):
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

    def test_shelf_book_links_to_work_detail(self):
        response = self.client.get(reverse("wishlist:detail"))

        self.assertContains(response, f"{self.work.get_absolute_url()}#edition-{self.edition.book_code}")
        self.assertContains(response, "مشاهده نسخه نشر نشر نمونه از کتاب کتاب نمونه")
        self.assertContains(response, "bookshelf-cover-fallback")

    def test_empty_shelf_has_catalog_action(self):
        WishlistItem.objects.all().delete()

        response = self.client.get(reverse("wishlist:detail"))

        self.assertContains(response, "قفسه شما هنوز خالی است")
        self.assertContains(response, reverse("catalog:list"))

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
