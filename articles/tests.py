from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Article


class ArticleListTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = get_user_model().objects.create_user(
            email="editor@example.com",
            password="test-pass",
            first_name="مریم",
            last_name="کتاب‌دوست",
        )
        cls.translation_article = Article.objects.create(
            title="هنر ترجمه ادبی",
            slug="literary-translation-test",
            excerpt="ترجمه خوب صدای نویسنده را به زبان تازه منتقل می‌کند.",
            body="مترجم میان دو زبان و دو فرهنگ پل می‌زند.",
            image="articles/literary-translation.webp",
            author=cls.author,
            is_published=True,
            published_at=datetime(2026, 11, 29, 8, tzinfo=timezone.utc),
        )
        Article.objects.create(
            title="ساختن عادت مطالعه",
            slug="reading-habit-test",
            excerpt="هر روز زمانی کوتاه برای خواندن کنار بگذارید.",
            body="پیوستگی از تعداد صفحه مهم‌تر است.",
            author=cls.author,
            is_published=True,
            published_at=datetime(2026, 11, 28, 8, tzinfo=timezone.utc),
        )

    def test_list_uses_two_column_grid_with_fully_visible_article_images(self):
        response = self.client.get(reverse("articles:list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "grid-cols-1 gap-6 lg:grid-cols-2")
        self.assertContains(response, 'dir="ltr" class="article-grid')
        self.assertContains(response, "grid-cols-[9rem_minmax(0,1fr)]", count=2)
        self.assertContains(response, "sm:grid-cols-[12rem_minmax(0,1fr)]", count=2)
        self.assertContains(response, "xl:grid-cols-[18rem_minmax(0,1fr)]", count=2)
        self.assertContains(response, "aspect-[8/5]", count=2)
        self.assertContains(response, "object-cover", count=1)
        self.assertContains(response, 'class="article-card__body flex h-full min-w-0 flex-col py-1 sm:py-2"', count=2)
        self.assertContains(response, 'class="article-card__title mt-2 text-lg', count=2)
        self.assertContains(response, 'class="article-card__excerpt mt-1 text-sm', count=2)
        self.assertContains(response, 'class="mt-auto pt-2"', count=2)
        self.assertContains(response, "مطالعه جزئیات")

    def test_articles_are_ordered_newest_first(self):
        response = self.client.get(reverse("articles:list"))
        content = response.content.decode()

        older_article_position = content.index("ساختن عادت مطالعه")
        newer_article_position = content.index(self.translation_article.title)
        self.assertLess(newer_article_position, older_article_position)

    def test_article_date_is_right_aligned_above_title(self):
        response = self.client.get(reverse("articles:list"))
        content = response.content.decode()

        date_position = content.index('class="text-right text-xs text-muted"')
        title_position = content.index('<h2 class="article-card__title mt-2', date_position)
        self.assertLess(date_position, title_position)

    def test_search_label_is_accessible_but_not_visually_displayed(self):
        response = self.client.get(reverse("articles:list"))

        self.assertContains(
            response,
            '<label for="article-search" class="sr-only">جست‌وجوی مقاله</label>',
            html=True,
        )

    def test_search_form_has_a_real_submit_button_for_keyboard_submission(self):
        response = self.client.get(reverse("articles:list"))

        self.assertContains(response, 'type="submit"')
        self.assertContains(response, 'data-article-submit')
        self.assertContains(response, 'aria-label="جست‌وجوی مقاله"')

    def test_list_displays_only_jalali_date_in_article_metadata(self):
        response = self.client.get(reverse("articles:list"))

        self.assertContains(response, "۸ آذر ۱۴۰۵")
        self.assertNotContains(response, "مریم کتاب‌دوست")

    def test_ajax_search_filters_articles_and_returns_complete_page(self):
        response = self.client.get(
            reverse("articles:list"),
            {"q": "ترجمه"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "articles/list.html")
        self.assertContains(response, "data-article-results")
        self.assertContains(response, self.translation_article.title)
        self.assertNotContains(response, "ساختن عادت مطالعه")
        self.assertContains(response, "۱ مقاله برای «ترجمه» پیدا شد")

    def test_search_can_match_article_body(self):
        response = self.client.get(reverse("articles:list"), {"q": "فرهنگ"})

        self.assertContains(response, self.translation_article.title)
        self.assertNotContains(response, "ساختن عادت مطالعه")

    def test_detail_displays_only_jalali_date_in_article_metadata(self):
        response = self.client.get(self.translation_article.get_absolute_url())

        self.assertContains(response, "۸ آذر ۱۴۰۵")
        self.assertNotContains(response, "مریم کتاب‌دوست")

    def test_detail_uses_responsive_sidebar_layout(self):
        response = self.client.get(self.translation_article.get_absolute_url())

        self.assertContains(response, 'aria-label="سایدبار مقاله"')
        self.assertContains(response, "lg:grid-cols-[minmax(0,1fr)_19rem]")
        self.assertContains(response, "lg:sticky lg:top-24")
        self.assertContains(response, "در این مقاله")

    def test_detail_sidebar_lists_latest_articles_except_current_article(self):
        response = self.client.get(self.translation_article.get_absolute_url())

        self.assertContains(response, "ساختن عادت مطالعه")
        self.assertContains(
            response,
            'href="/articles/reading-habit-test/" class="group flex',
        )
        self.assertNotContains(
            response,
            'href="/articles/literary-translation-test/" class="group flex',
        )

    def test_excerpt_is_trimmed_after_24_words_with_three_dots(self):
        words = [f"word{chr(97 + index // 26)}{chr(97 + index % 26)}" for index in range(30)]
        self.translation_article.excerpt = " ".join(words)
        self.translation_article.save(update_fields=["excerpt"])

        response = self.client.get(reverse("articles:list"))

        expected = " ".join(words[:20]) + "..."
        self.assertContains(response, expected)
        self.assertNotContains(response, words[20])
