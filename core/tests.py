from datetime import datetime, timezone

from django.test import TestCase, override_settings
from django.template.defaultfilters import truncatewords
from django.urls import reverse
from accounts.models import User
from articles.models import Article
from cart.models import CartItem
from catalog.models import Edition, Work
from orders.models import Order, OrderItem
from payments.models import Payment
from core.forms import ContactForm
from core.models import ContactMessage


class AdminInterfaceTests(TestCase):
    def test_admin_login_uses_default_persian_rtl_layout(self):
        response = self.client.get(reverse("admin:login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'lang="fa" dir="rtl"')
        self.assertContains(response, "admin/css/elibook-admin.css")
        self.assertContains(response, 'id="login-form"')
        self.assertContains(response, "ورود")
        self.assertNotContains(response, "login-intro")

    def test_admin_index_uses_default_dashboard_and_persian_app_names(self):
        admin_user = User.objects.create_superuser(
            email="admin@example.com",
            password="StrongPass123!",
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'dir="rtl"')
        self.assertContains(response, "ارتباط با مشتریان")
        self.assertContains(response, "پیام‌های تماس")
        self.assertNotContains(response, "dashboard-hero")

    def test_admin_change_list_has_a_short_persian_heading(self):
        admin_user = User.objects.create_superuser(
            email="admin@example.com",
            password="StrongPass123!",
        )
        self.client.force_login(admin_user)

        response = self.client.get(
            reverse("admin:core_newslettersubscription_changelist")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>عضویت‌های خبرنامه</h1>", html=True)
        self.assertNotContains(response, "Select عضویت خبرنامه to change")


class ContactFormTests(TestCase):
    def test_contact_form_has_only_requested_persian_fields(self):
        form = ContactForm()

        self.assertEqual(list(form.fields), ["name", "phone", "message"])
        self.assertEqual(form.fields["name"].label, "نام و نام خانوادگی")
        self.assertEqual(form.fields["phone"].label, "شماره تماس")
        self.assertEqual(form.fields["message"].label, "پیام شما")
        self.assertEqual(
            form.fields["name"].widget.attrs["placeholder"],
            "مثلا الناز یوسفی",
        )
        self.assertEqual(
            form.fields["phone"].widget.attrs["placeholder"],
            "۰۹xxxxxxxxx",
        )
        self.assertEqual(
            form.fields["message"].widget.attrs["placeholder"],
            "سوال خود را بنویسید...",
        )

    def test_contact_form_submission_is_saved(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "name": "الناز یوسفی",
                "phone": "09123456789",
                "message": "یک سوال درباره سفارش دارم.",
            },
        )

        self.assertRedirects(response, reverse("core:contact"))
        contact_message = ContactMessage.objects.get()
        self.assertEqual(contact_message.name, "الناز یوسفی")
        self.assertEqual(contact_message.phone, "09123456789")
        self.assertEqual(contact_message.subject, "پیام تماس از الناز یوسفی")

class StoreFlowTests(TestCase):
    fixtures = ["demo_data.json"]
    def setUp(self): self.user = User.objects.create_user(email="reader@example.com", password="StrongPass123!", first_name="کتاب‌خوان")
    def test_public_pages_render(self):
        urls = [reverse("core:home"), reverse("core:about"), reverse("core:contact"), reverse("catalog:list"), reverse("articles:list"), Work.objects.first().get_absolute_url()]
        for url in urls:
            with self.subTest(url=url): self.assertEqual(self.client.get(url).status_code, 200)
    def test_all_internal_pages_use_the_shared_breadcrumb_component(self):
        work = Work.objects.first()
        article = Article.objects.first()
        publisher = work.editions.first().publisher
        urls = [
            reverse("core:about"),
            reverse("core:contact"),
            reverse("accounts:login"),
            reverse("accounts:signup"),
            reverse("catalog:list"),
            work.get_absolute_url(),
            publisher.get_absolute_url(),
            reverse("articles:list"),
            article.get_absolute_url(),
            reverse("cart:detail"),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "data-breadcrumbs", count=1)
                self.assertContains(response, 'aria-current="page"')

        home_response = self.client.get(reverse("core:home"))
        self.assertNotContains(home_response, "data-breadcrumbs")
    def test_mobile_menu_uses_current_versioned_assets(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "mobile-menu-layer lg:hidden")
        self.assertContains(response, 'href="/" class="flex items-center gap-2 rounded-2xl" aria-label="رفتن به صفحه اصلی الی‌بوک"')
        self.assertContains(response, "styles.css?v=20261227-order-grid")
        self.assertContains(response, "vendor/lucide/lucide.min.js")
        self.assertContains(response, "main.js?v=20261227-order-dialog")
    def test_home_uses_featured_publisher_logos(self):
        response = self.client.get(reverse("core:home"))
        section = response.content.decode().split('id="featured-publishers"', 1)[1].split('</section>', 1)[0]
        self.assertIn("ناشران منتخب", section)
        self.assertContains(response, "vendor/swiper/swiper-bundle.min.js", count=1)
        self.assertContains(response, "js/publisher-slider.js", count=1)
        self.assertIn('data-publisher-slider', section)
        self.assertEqual(section.count('class="swiper-slide '), 8)
        self.assertEqual(section.count('role="listitem"'), 8)
        for publisher in response.context["publishers"]:
            self.assertEqual(section.count(f'href="{publisher.get_absolute_url()}"'), 1)
        self.assertContains(response, "images/publishers/cheshmeh.webp")
        self.assertContains(response, "images/publishers/moein.webp")
        self.assertContains(response, "نشر معین")
        self.assertNotContains(response, "نشر مرکز")
    def test_publisher_card_counts_each_active_title_once(self):
        first, second = Edition.objects.order_by("publisher_id", "pk")[:2]
        first.publisher.editions.update(is_active=False)
        Edition.objects.filter(pk__in=[first.pk, second.pk]).update(
            publisher=first.publisher, work=first.work, is_active=True,
        )

        response = self.client.get(reverse("core:home"))
        publisher = response.context["publishers"][0]
        self.assertEqual(publisher.pk, first.publisher_id)
        self.assertEqual(publisher.title_count, 1)
    def test_home_shows_local_classics_article_after_bestsellers(self):
        Article.objects.filter(slug="reading-classics").update(is_featured=True)
        response = self.client.get(reverse("core:home"))
        content = response.content.decode()
        self.assertContains(response, "کلاسیک‌ها هنوز با ما حرف می‌زنند", count=1)
        self.assertLess(content.index('id="new-books"'), content.index(response.context["featured_article"].get_absolute_url()))
        self.assertLess(content.index(response.context["featured_article"].get_absolute_url()), content.index('id="best-books"'))
        self.assertContains(response, "images/classic-literature-editorial.webp")
        self.assertLess(content.index('id="best-books"'), content.index("کلاسیک‌ها هنوز با ما حرف می‌زنند"))
    def test_home_recommends_other_featured_books(self):
        Work.objects.update(is_featured=True)
        response = self.client.get(reverse("core:home"))
        shown = {item.work_id for key in ("new_editions", "best_editions") for item in response.context[key]}
        picks = response.context["recommended_editions"]
        self.assertEqual(len({item.work_id for item in picks}), 4)
        self.assertTrue(all(item.work_id not in shown and item.is_available for item in picks))
        self.assertContains(response, 'id="recommended-books"')
        Work.objects.update(is_featured=False)
        self.assertNotContains(self.client.get(reverse("core:home")), 'id="recommended-books"')

    def test_spotlight_has_distinct_available_books_and_links(self):
        response = self.client.get(reverse("core:home"))
        spotlight = response.context["spotlight"]
        self.assertEqual(len({edition.work_id for edition in spotlight}), 3)
        self.assertContains(response, "data-spotlight-controls")
        self.assertNotContains(response, "data-spotlight-autoplay")
        self.assertContains(response, 'data-step="-1"')
        self.assertContains(response, 'data-step="1"')
        for edition in spotlight:
            self.assertTrue(edition.is_available)
            self.assertContains(response, f'href="{edition.work.get_absolute_url()}" data-spotlight-link')

    def test_single_work_has_no_useless_spotlight_controls(self):
        Edition.objects.exclude(work=Work.objects.first()).update(stock=0)
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "data-spotlight-link", count=1)
        self.assertNotContains(response, "data-spotlight-controls")
        self.assertNotContains(response, "data-spotlight-autoplay")

    def test_mobile_home_has_header_search_and_distinct_category_icons(self):
        response = self.client.get(reverse("core:home"))
        header = response.content.decode().split("</header>", 1)[0]
        self.assertIn('aria-controls="site-search"', header)
        self.assertIn('id="global-search"', header)
        icons = {category.icon for category in response.context["categories"]}
        self.assertEqual(len(icons), 8)
        for icon in icons:
            self.assertContains(response, f'data-lucide="{icon}"')
    def test_home_truncates_featured_article_excerpts_consistently(self):
        response = self.client.get(reverse("core:home"))
        for article in (
            Article.objects.get(is_featured=True),
            Article.objects.get(slug="reading-classics"),
        ):
            self.assertContains(response, truncatewords(article.excerpt, 24))
    def test_home_shows_only_one_edition_per_work(self):
        response = self.client.get(reverse("core:home"))
        for context_name in ("new_editions", "best_editions"):
            editions = list(response.context[context_name])
            work_ids = [edition.work_id for edition in editions]
            self.assertEqual(len(work_ids), len(set(work_ids)))
            self.assertTrue(all(edition.stock > 0 for edition in editions))
        self.assertLessEqual(len(response.context["new_editions"]), 4)
        self.assertLessEqual(len(response.context["best_editions"]), 4)
        content = response.content.decode()
        for section_id in ("new-books", "best-books"):
            section = content.split(f'id="{section_id}"', 1)[1].split('</section>', 1)[0]
            self.assertEqual(section.count('role="listitem"'), 4)
            self.assertIn("grid-cols-1", section)
            self.assertIn("sm:grid-cols-2", section)
            self.assertIn("md:grid-cols-3", section)
            self.assertIn("lg:grid-cols-4", section)
            self.assertEqual(section.count('class="home-book-card '), 4)
            self.assertNotIn('<form', section)
            context_name = "new_editions" if section_id == "new-books" else "best_editions"
            for edition in response.context[context_name]:
                self.assertEqual(section.count(f'href="{edition.work.get_absolute_url()}"'), 1)

    def test_shared_book_cards_show_persian_prices_and_discount(self):
        Edition.objects.filter(stock__gt=0).update(price=1_250_000, sale_price=1_000_000)
        Work.objects.update(is_featured=True)
        response = self.client.get(reverse("core:home"))
        content = response.content.decode()
        for section_id in ("new-books", "best-books", "recommended-books"):
            with self.subTest(section=section_id):
                section = content.split(f'id="{section_id}"', 1)[1].split("</section>", 1)[0]
                self.assertNotIn("امتیاز", section)
                self.assertNotIn('data-lucide="star"', section)
                self.assertEqual(section.count("۱٬۰۰۰٬۰۰۰"), 4)
                self.assertEqual(section.count("۱٬۲۵۰٬۰۰۰"), 4)
                self.assertEqual(section.count("۲۰٪"), 4)

    def test_book_detail_keeps_all_active_editions(self):
        work = Work.objects.annotate().filter(editions__is_active=True).first()
        expected_ids = set(work.editions.filter(is_active=True).values_list("id", flat=True))
        response = self.client.get(work.get_absolute_url())
        actual_ids = {edition.id for edition in response.context["editions"]}
        self.assertEqual(actual_ids, expected_ids)
    def test_catalog_list_shows_only_one_edition_per_work(self):
        for sort in ("newest", "bestselling", "popular", "price_low"):
            with self.subTest(sort=sort):
                response = self.client.get(reverse("catalog:list"), {"sort": sort})
                editions = list(response.context["page_obj"].object_list)
                work_ids = [edition.work_id for edition in editions]
                self.assertEqual(len(work_ids), len(set(work_ids)))
                self.assertTrue(all(edition.stock > 0 for edition in editions))
    def test_profile_order_history_shows_books_payment_and_delivery_details(self):
        self.client.force_login(self.user)
        edition = Edition.objects.filter(stock__gt=0).select_related("work", "publisher").first()
        order = Order.objects.create(
            user=self.user,
            status="paid",
            recipient_name="خواننده نمونه",
            phone="09121234567",
            province="تهران",
            city="تهران",
            postal_code="1234567890",
            address="خیابان کتاب، پلاک ۲۶",
            subtotal=edition.current_price,
            shipping_cost=70_000,
            total=edition.current_price + 70_000,
        )
        OrderItem.objects.create(
            order=order,
            edition=edition,
            title=edition.work.title_fa,
            publisher=edition.publisher.name,
            unit_price=edition.current_price,
            quantity=1,
        )
        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, "profile-order-card")
        self.assertContains(response, f'aria-controls="order-dialog-{order.id}"')
        self.assertContains(response, f'<dialog id="order-dialog-{order.id}"')
        self.assertContains(response, order.recipient_name)
        self.assertContains(response, order.address)
        self.assertContains(response, "۷۰٬۰۰۰ تومان")
        self.assertNotContains(response, "دریافت فاکتور")
        self.assertContains(response, "۱ عنوان")
        self.assertNotContains(response, "data-order-items-toggle")
        self.assertNotContains(response, f'id="order-items-{order.id}"')
        self.assertContains(response, "data-order-details-open")
        summary, details = response.content.decode().split(f'<dialog id="order-dialog-{order.pk}"')
        self.assertNotIn(edition.work.title_fa, summary)
        self.assertIn(edition.work.title_fa, details.split("</dialog>")[0])
        self.assertContains(response, "پرداخت‌شده")
        self.assertNotContains(response, "قیمت واحد")
        self.assertNotContains(response, "عنوان کتاب")
        self.assertNotContains(response, "مبلغ نهایی")
        self.assertNotContains(response, f"سفارش {order.number}")
        self.assertContains(response, 'role="status"')
        self.assertNotContains(response, 'data-lucide="badge-check"')
        self.assertNotContains(response, "مشاهده صفحه سفارش")
        self.assertNotContains(response, "اطلاعات ارسال و پرداخت")

        order.status = "cancelled"
        order.save(update_fields=["status"])
        cancelled_response = self.client.get(reverse("accounts:profile"))
        self.assertContains(cancelled_response, "لغوشده")
        self.assertContains(cancelled_response, "profile-order-status--cancelled")

    def test_order_card_and_dialog_use_persian_weekday_after_tehran_midnight(self):
        self.client.force_login(self.user)
        order = Order.objects.create(user=self.user, subtotal=100_000, total=100_000)
        Order.objects.filter(pk=order.pk).update(
            created_at=datetime(2026, 11, 26, 21, 5, tzinfo=timezone.utc),
        )
        response = self.client.get(reverse("accounts:profile"), HTTP_ACCEPT_LANGUAGE="en-US")

        self.assertContains(response, "جمعه ۶ آذر ۱۴۰۵", count=2)
        self.assertContains(response, "ساعت ۰۰:۳۵", count=2)
        self.assertNotContains(response, "Friday")

    def test_order_dialog_shows_only_own_shipment_and_verified_payment(self):
        self.client.force_login(self.user)
        order = Order.objects.create(
            user=self.user, status="shipped", subtotal=200_000, total=200_000,
            recipient_name="خواننده نمونه", phone="09121234567", province="تهران",
            city="تهران", postal_code="1234567890", address="خیابان کتاب",
            shipping_method="پست پیشتاز", tracking_code="12345678",
            tracking_url="https://example.com/track",
        )
        Payment.objects.create(
            order=order, authority="private-authority", status="verified",
            amount=order.total, ref_id="REF-123", raw_response={"data": {"card_pan": "123456******7890"}},
        )
        Payment.objects.create(
            order=order, authority="failed-attempt", status="failed", amount=order.total, ref_id="failed-ref",
        )
        other = User.objects.create_user(email="other@example.com")
        Order.objects.create(user=other, subtotal=1, total=1, address="نشانی کاربر دیگر")

        response = self.client.get(reverse("accounts:profile"))
        self.assertContains(response, 'class="order-dialog"', count=1)
        self.assertContains(response, order.shipping_method)
        self.assertContains(response, order.tracking_url)
        self.assertContains(response, "۱۲۳۴۵۶۷۸")
        self.assertContains(response, "REF-۱۲۳")
        self.assertContains(response, "**** ۷۸۹۰")
        for private_value in ("failed-ref", "private-authority", "123456******", "۱۲۳۴۵۶******", "نشانی کاربر دیگر"):
            self.assertNotContains(response, private_value)

    def test_pending_order_dialog_offers_payment_without_tracking(self):
        self.client.force_login(self.user)
        order = Order.objects.create(user=self.user, subtotal=100_000, total=100_000)
        response = self.client.get(reverse("accounts:profile"))
        dialog = response.content.decode().split(f'<dialog id="order-dialog-{order.pk}"')[1].split("</dialog>")[0]
        self.assertIn("پرداخت نشده", dialog)
        self.assertIn(reverse("payments:start", args=[order.pk]), dialog)
        self.assertNotIn("کد رهگیری مرسوله", dialog)
        self.assertNotIn("پیگیری", dialog)

    def test_out_of_stock_cannot_be_added(self):
        edition = Edition.objects.filter(stock=0).first(); response = self.client.post(reverse("cart:add", args=[edition.id]))
        self.assertEqual(response.status_code, 302); self.assertFalse(CartItem.objects.exists())
    @override_settings(PAYMENT_GATEWAY="sandbox")
    def test_cart_checkout_and_sandbox_payment(self):
        self.client.force_login(self.user); edition = Edition.objects.filter(stock__gt=2).first(); self.client.post(reverse("cart:add", args=[edition.id]))
        self.assertEqual(self.user.cart.count, 1)
        data = {"recipient_name": "خواننده نمونه", "phone": "09121234567", "province": "تهران", "city": "تهران", "postal_code": "1234567890", "address": "خیابان کتاب، پلاک ۲۶"}
        response = self.client.post(reverse("orders:checkout"), data); self.assertEqual(response.status_code, 302)
        order = Order.objects.get(user=self.user); response = self.client.get(response.url); self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(response.url).status_code, 200)
        authority = order.payments.get().authority
        response = self.client.get(reverse("payments:callback") + f"?authority={authority}&status=ok"); self.assertEqual(response.status_code, 302)
        order.refresh_from_db(); self.assertEqual(order.status, "paid")
    def test_review_requires_login(self):
        work = Work.objects.first(); response = self.client.post(reverse("reviews:add", args=[work.id]), {"rating": 5, "body": "کتاب بسیار خوبی بود."})
        self.assertEqual(response.status_code, 302); self.assertIn(reverse("accounts:login"), response.url)

