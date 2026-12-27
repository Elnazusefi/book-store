from datetime import datetime, timezone

from django.core.exceptions import ValidationError
from django.template import Context, Template
from django.test import TestCase
from django.urls import reverse

from .models import Edition, Publisher, Work

class PublisherPageTests(TestCase):
    fixtures = ["demo_data.json"]

    def test_publisher_page_uses_the_same_featured_logo_as_home(self):
        publisher = Publisher.objects.get(slug="publisher-1")

        response = self.client.get(reverse("catalog:publisher", args=[publisher.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "images/publishers/cheshmeh.webp")
        self.assertNotContains(response, "bg-secondary/60")

    def test_publisher_cards_link_to_the_listed_edition_and_show_stock(self):
        publisher = Publisher.objects.get(slug="publisher-1")
        edition = publisher.editions.filter(is_active=True).first()
        edition.stock = 0
        edition.save()

        response = self.client.get(publisher.get_absolute_url())

        count = len(response.context["page_obj"])
        self.assertTemplateUsed(response, "partials/catalog_book_card.html", count=count)
        self.assertTemplateUsed(response, "partials/book_card_cover.html", count=count)
        self.assertContains(response, 'class="home-book-footer"', count=count)
        self.assertContains(response, f'href="{edition.work.get_absolute_url()}#edition-{edition.book_code}"')
        self.assertContains(response, "ناموجود")
        self.assertNotContains(response, "افزودن به سبد")
        self.assertNotContains(response, "discount-ribbon")


class BookListPageTests(TestCase):
    fixtures = ["demo_data.json"]

    def test_book_list_uses_publisher_covers_in_the_responsive_card_grid(self):
        response = self.client.get(reverse("catalog:list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'class="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3 md:gap-5 xl:grid-cols-4"',
        )
        self.assertContains(
            response,
            'class="home-book-card ',
            count=len(response.context["page_obj"].object_list),
        )
        self.assertNotContains(response, "xl:grid-cols-5")
        self.assertTemplateUsed(
            response, "partials/book_card_cover.html", count=len(response.context["page_obj"])
        )
        self.assertNotContains(response, "home-book-stage")
        self.assertNotContains(response, "home-book-rating")
        self.assertNotContains(response, 'data-lucide="star"')

    def test_book_list_filters_are_an_auto_applying_sidebar(self):
        response = self.client.get(
            reverse("catalog:list"),
            {"q": "کتاب", "category": "fiction", "sort": "popular"},
        )

        self.assertContains(response, "data-catalog-page")
        self.assertContains(response, "data-catalog-filter-form")
        self.assertContains(response, "data-catalog-results")
        self.assertContains(response, "lg:grid-cols-[16rem_minmax(0,1fr)]")
        self.assertContains(response, "absolute end-0 top-0 hidden size-10")
        self.assertContains(response, 'name="q" value="کتاب"')
        self.assertContains(response, '<option value="popular" selected>محبوب‌ترین</option>', html=True)
        self.assertNotContains(response, ">اعمال<")
        self.assertNotContains(response, "تغییر فیلترها به‌صورت خودکار")

    def test_search_is_limited_to_the_selected_category(self):
        unfiltered_response = self.client.get(reverse("catalog:list"), {"q": "انسان"})
        unfiltered_categories = {
            edition.work.category.slug
            for edition in unfiltered_response.context["page_obj"].object_list
        }
        self.assertIn("history-science", unfiltered_categories)
        self.assertIn("psychology", unfiltered_categories)

        filtered_response = self.client.get(
            reverse("catalog:list"),
            {"q": "انسان", "category": "psychology"},
        )
        filtered_editions = list(filtered_response.context["page_obj"].object_list)

        self.assertTrue(filtered_editions)
        self.assertTrue(
            all(edition.work.category.slug == "psychology" for edition in filtered_editions)
        )
        self.assertNotContains(filtered_response, "انسان خردمند")
        self.assertNotContains(filtered_response, "انسان خداگونه")


class BookDetailPageTests(TestCase):
    fixtures = ["demo_data.json"]

    def test_book_detail_starts_with_summary_before_edition_comparison(self):
        work = Work.objects.prefetch_related("editions").first()

        response = self.client.get(work.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="editions"')
        content = response.content.decode()
        self.assertTrue(work.summary)
        self.assertIn(work.summary, content.split('id="editions"', 1)[0])
        self.assertIn('href="#about-book"', content)
        self.assertContains(response, 'id="about-book"')
        self.assertContains(response, 'id="reviews"')
        self.assertNotContains(response, 'class="book-detail-hero')
        self.assertNotContains(response, 'class="quick-buy-card"')
        self.assertNotContains(response, 'class="book-section-nav"')
        self.assertContains(response, "data-wishlist-form", count=len(response.context["editions"]))
        self.assertContains(response, 'aria-pressed="false"')
        edition_count = str(len(response.context["editions"])).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
        review_count = str(len(response.context["reviews"])).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
        self.assertContains(response, f">{edition_count}</strong> نسخه")
        self.assertContains(response, f">{review_count}</strong> نظر درباره این کتاب")
        self.assertContains(response, 'href="#reviews"')
        self.assertIsNotNone(response.context["primary_edition"])
        self.assertEqual(len(response.context["reviews"]), 3)

    def test_missing_summary_uses_short_description(self):
        work = Work.objects.first()
        work.summary = ""
        work.description = "داستانی درباره " + "زندگی " * 60
        work.save()
        intro = self.client.get(work.get_absolute_url()).content.decode().split('id="editions"', 1)[0]
        self.assertIn("داستانی درباره زندگی", intro)
        self.assertNotIn(work.description, intro)

    def test_each_edition_has_a_linkable_comparison_card(self):
        work = Work.objects.prefetch_related("editions").first()
        edition = work.editions.filter(is_active=True).first()

        response = self.client.get(work.get_absolute_url())

        self.assertContains(response, f'id="edition-{edition.book_code}"')

    def test_each_edition_has_mobile_details_dialog(self):
        work = Work.objects.prefetch_related("editions").first()

        response = self.client.get(work.get_absolute_url())
        content = response.content.decode()

        for edition in response.context["editions"]:
            trigger = f'data-edition-details-open="edition-details-{edition.id}"'
            self.assertContains(
                response,
                trigger,
            )
            self.assertContains(response, f'id="edition-details-{edition.id}"')
            self.assertLess(
                content.index(trigger),
                content.index(reverse("cart:add", args=[edition.id]), content.index(trigger)),
            )
        self.assertContains(
            response,
            'data-edition-details-dialog',
            count=len(response.context["editions"]),
        )

    def test_detail_page_displays_numbers_with_persian_digits(self):
        work = Work.objects.prefetch_related("editions").first()
        edition = work.editions.filter(is_active=True).first()

        response = self.client.get(work.get_absolute_url())

        persian_code = edition.book_code.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
        self.assertContains(response, f"<dd>{persian_code}</dd>", html=True)

    def test_reader_reviews_show_their_jalali_date_and_local_time(self):
        work = Work.objects.first()

        response = self.client.get(work.get_absolute_url())

        self.assertContains(
            response,
            '<time datetime="2026-11-20T13:30:00+03:30" '
            'class="mt-1 block text-xs tabular-nums text-muted">'
            '۱۴۰۵/۰۸/۲۹، ساعت ۱۳:۳۰</time>',
            html=True,
        )

    def test_unavailable_editions_do_not_render_discount_badges(self):
        work = Work.objects.prefetch_related("editions").first()
        work.editions.update(stock=0)

        response = self.client.get(work.get_absolute_url())

        self.assertNotContains(response, "٪ تخفیف")

    def test_recommended_edition_is_first_and_unavailable_editions_are_last(self):
        work = Work.objects.get(title_en="The Death of Ivan Ilyich")

        response = self.client.get(work.get_absolute_url())

        editions = response.context["editions"]
        primary_edition = response.context["primary_edition"]
        self.assertEqual(editions[0], primary_edition)
        availability = [edition.is_available for edition in editions]
        self.assertEqual(availability, sorted(availability, reverse=True))


class EditionBookCodeTests(TestCase):
    fixtures = ["demo_data.json"]

    def test_book_code_accepts_only_four_or_five_ascii_digits(self):
        edition = Edition.objects.first()
        for invalid_code in ("EL-1001", "123", "123456", "۱۲۳۴"):
            edition.book_code = invalid_code
            with self.assertRaises(ValidationError):
                edition.full_clean()

        edition.book_code = "99999"
        edition.full_clean()

    def test_persian_digits_filter_localizes_digits_and_separators(self):
        rendered = Template(
            "{% load persian_numbers %}{{ value|persian_digits }}"
        ).render(Context({"value": "123,456.7"}))

        self.assertEqual(rendered, "۱۲۳٬۴۵۶٫۷")

    def test_persian_digits_filter_preserves_sentence_punctuation(self):
        rendered = Template(
            "{% load persian_numbers %}{{ value|persian_digits }}"
        ).render(Context({"value": "این عنوان را مقایسه کنید."}))

        self.assertEqual(rendered, "این عنوان را مقایسه کنید.")

    def test_persian_digits_filter_is_available_in_every_template(self):
        rendered = Template("{{ value|persian_digits }}").render(
            Context({"value": "Page 12"})
        )

        self.assertEqual(rendered, "Page ۱۲")

    def test_minute_countdown_formats_seconds_as_persian_minutes(self):
        rendered = Template("{{ value|minute_countdown }}").render(
            Context({"value": 119})
        )

        self.assertEqual(rendered, "۰۱:۵۹")

    def test_persian_phone_groups_the_user_mobile_number(self):
        rendered = Template("{{ value|persian_phone }}").render(
            Context({"value": "09034197544"})
        )

        self.assertEqual(rendered, "۰۹۰۳-۴۱۹-۷۵۴۴")

    def test_jalali_datetime_filter_uses_tehran_local_time(self):
        rendered = Template("{{ value|jalali_datetime }}").render(
            Context({"value": datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)})
        )

        self.assertEqual(rendered, "۱۴۰۵/۰۸/۲۹، ساعت ۱۳:۳۰")

    def test_unavailable_edition_does_not_expose_discount(self):
        edition = Edition.objects.first()
        edition.stock = 0

        self.assertEqual(edition.discount_percent, 0)
        self.assertEqual(edition.current_price, edition.price)

    def test_saving_zero_stock_clears_stored_sale_price(self):
        edition = Edition.objects.filter(sale_price__isnull=False).first()
        edition.stock = 0
        edition.save(update_fields=["stock"])
        edition.refresh_from_db()

        self.assertIsNone(edition.sale_price)
