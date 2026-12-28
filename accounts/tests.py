from datetime import date, timedelta
from unittest.mock import Mock, patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import (
    AddressForm,
    INVALID_PHONE_MESSAGE,
    PhoneRequestForm,
)
from .models import Address, OTPChallenge, User
from .services import OTPDeliveryError, send_otp
from cart.models import Cart, CartItem
from catalog.models import Author, Category, Edition, Publisher, Work


class PhoneRequestFormTests(TestCase):
    def test_mobile_number_accepts_persian_digits_and_country_code(self):
        persian = PhoneRequestForm(data={"phone": "۰۹۱۲۱۲۳۴۵۶۷"})
        international = PhoneRequestForm(data={"phone": "+989121234567"})

        self.assertTrue(persian.is_valid())
        self.assertEqual(persian.cleaned_data["phone"], "09121234567")
        self.assertTrue(international.is_valid())
        self.assertEqual(international.cleaned_data["phone"], "09121234567")

    def test_invalid_mobile_has_a_persian_inline_error(self):
        form = PhoneRequestForm(data={"phone": "02112345678"})

        self.assertFalse(form.is_valid())
        self.assertIn(INVALID_PHONE_MESSAGE, form.errors["phone"])


@override_settings(
    OTP_BACKEND="melipayamak",
    MELIPAYAMAK_USERNAME="panel-user",
    MELIPAYAMAK_API_KEY="api-key",
    MELIPAYAMAK_FROM="500012345",
    MELIPAYAMAK_OTP_BODY_ID="",
    MELIPAYAMAK_TIMEOUT_SECONDS=10,
    OTP_LOG_CODE=False,
)
class MelipayamakDeliveryTests(TestCase):
    @patch("accounts.services.requests.post")
    def test_send_otp_posts_expected_credentials_and_code(self, post):
        response = Mock()
        response.json.return_value = "1234567890123456"
        response.raise_for_status.return_value = None
        post.return_value = response

        send_otp("09121234567", "654321")

        post.assert_called_once_with(
            "https://rest.payamak-panel.com/api/SendSMS/SendOtp",
            data={
                "username": "panel-user",
                "password": "api-key",
                "to": "09121234567",
                "from": "500012345",
                "code": "654321",
            },
            timeout=10,
        )

    @override_settings(MELIPAYAMAK_OTP_BODY_ID="24680")
    @patch("accounts.services.requests.post")
    def test_approved_otp_template_uses_shared_service_line(self, post):
        response = Mock()
        response.json.return_value = "1234567890123456"
        response.raise_for_status.return_value = None
        post.return_value = response

        send_otp("09121234567", "654321")

        post.assert_called_once_with(
            "https://rest.payamak-panel.com/api/SendSMS/BaseServiceNumber",
            data={
                "username": "panel-user",
                "password": "api-key",
                "text": "654321",
                "to": "09121234567",
                "bodyId": "24680",
            },
            timeout=10,
        )

    @override_settings(MELIPAYAMAK_FROM="")
    @patch("accounts.services.requests.post")
    def test_sender_is_discovered_from_panel_when_env_value_is_empty(self, post):
        numbers_response = Mock()
        numbers_response.json.return_value = {
            "MyBase": {"Value": "Ok", "RetStatus": 1, "StrRetStatus": "Ok"},
            "Data": [{"Number": "500012345"}],
        }
        numbers_response.raise_for_status.return_value = None
        send_response = Mock()
        send_response.json.return_value = "1234567890123456"
        send_response.raise_for_status.return_value = None
        post.side_effect = [numbers_response, send_response]

        send_otp("09121234567", "654321")

        self.assertEqual(post.call_count, 2)
        self.assertEqual(post.call_args_list[1].kwargs["data"]["from"], "500012345")

    @override_settings(DEBUG=True, OTP_LOG_CODE=True)
    @patch("accounts.services.requests.post")
    @patch("accounts.services.logger.warning")
    def test_development_send_logs_masked_phone_and_otp(self, warning, post):
        response = Mock()
        response.json.return_value = "1234567890123456"
        response.raise_for_status.return_value = None
        post.return_value = response

        send_otp("09121234567", "654321")

        warning.assert_called_once_with(
            "Development OTP for ***%s: %s",
            "4567",
            "654321",
        )

    @override_settings(DEBUG=True, OTP_LOG_CODE=True)
    @patch("accounts.services.requests.post")
    @patch("accounts.services.logger.warning")
    def test_development_otp_stays_available_when_provider_fails(self, warning, post):
        response = Mock()
        response.json.return_value = 11
        response.raise_for_status.return_value = None
        post.return_value = response

        result = send_otp("09121234567", "654321")

        self.assertEqual(result, "")
        self.assertEqual(warning.call_count, 2)
        warning.assert_any_call(
            "Development OTP for ***%s: %s",
            "4567",
            "654321",
        )
        warning.assert_any_call(
            "Melipayamak delivery failed; keeping the development OTP active"
        )

    @override_settings(DEBUG=False, OTP_LOG_CODE=False)
    @patch("accounts.services.requests.post")
    @patch("accounts.services.logger.warning")
    def test_production_send_does_not_log_the_otp(self, warning, post):
        response = Mock()
        response.json.return_value = "1234567890123456"
        response.raise_for_status.return_value = None
        post.return_value = response

        send_otp("09121234567", "654321")

        warning.assert_not_called()

    @patch("accounts.services.requests.post")
    def test_provider_error_is_translated_to_a_useful_message(self, post):
        response = Mock()
        response.json.return_value = 5
        response.raise_for_status.return_value = None
        post.return_value = response

        with self.assertRaisesMessage(OTPDeliveryError, "شماره فرستنده معتبر نیست"):
            send_otp("09121234567", "654321")


@override_settings(
    OTP_BACKEND="console",
    OTP_EXPOSE_CODE=True,
    OTP_LOG_CODE=False,
    OTP_RESEND_SECONDS=0,
)
class PhoneOTPFlowTests(TestCase):
    phone = "09121234567"

    def create_edition(self, stock=3):
        category = Category.objects.create(name="Test category", slug="test-category")
        author = Author.objects.create(name="Test author", slug="test-author")
        publisher = Publisher.objects.create(name="Test publisher", slug="test-publisher")
        work = Work.objects.create(
            title_fa="Test book",
            slug="test-book",
            author=author,
            category=category,
            description="Test description",
        )
        return Edition.objects.create(
            book_code="9999",
            work=work,
            isbn="9780000000001",
            pages=100,
            publish_year_sh=1400,
            publish_year_ad=2021,
            publisher=publisher,
            price=100_000,
            stock=stock,
        )

    def request_code(self, follow=True):
        return self.client.post(
            reverse("accounts:login"),
            {"action": "request_code", "phone": self.phone},
            follow=follow,
        )

    def test_login_and_signup_render_the_same_passwordless_mobile_form(self):
        login_response = self.client.get(reverse("accounts:login"))
        signup_response = self.client.get(reverse("accounts:signup"))

        self.assertContains(login_response, "ورود و ثبت‌نام")
        self.assertContains(login_response, "شماره موبایل")
        self.assertNotContains(login_response, 'type="password"')
        self.assertContains(signup_response, "شماره موبایل")

    def test_request_creates_hashed_challenge_and_displays_dev_code(self):
        response = self.request_code()
        challenge = OTPChallenge.objects.get(phone=self.phone)
        code = self.client.session["accounts_pending_otp_dev_code"]

        self.assertNotEqual(challenge.code_hash, code)
        self.assertTrue(challenge.matches(code))
        self.assertContains(response, "حالت توسعه")
        self.assertContains(response, code.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")))
        self.assertContains(response, 'autocomplete="one-time-code"')

    def test_returning_directly_to_login_restarts_the_phone_step(self):
        self.request_code()

        response = self.client.get(reverse("accounts:login"))

        self.assertContains(response, "جهت ورود یا ثبت نام موبایل خود را وارد کنید.")
        self.assertNotContains(response, "کد تأیید را وارد کنید")
        self.assertNotContains(response, "ارسال مجدد تا")
        self.assertNotIn("accounts_pending_otp_id", self.client.session)

    def test_refreshing_the_verification_stage_keeps_the_pending_code(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"action": "request_code", "phone": self.phone},
        )

        self.assertRedirects(response, f"{reverse('accounts:login')}?stage=verify")
        refresh = self.client.get(f"{reverse('accounts:login')}?stage=verify")
        self.assertContains(refresh, "کد تأیید را وارد کنید")
        self.assertIn("accounts_pending_otp_id", self.client.session)

    def test_valid_code_creates_passwordless_user_and_logs_them_in(self):
        self.request_code()
        code = self.client.session["accounts_pending_otp_dev_code"]

        response = self.client.post(
            reverse("accounts:login"),
            {"action": "verify_code", "code": code},
        )

        user = User.objects.get(phone=self.phone)
        self.assertRedirects(response, reverse("accounts:profile"))
        self.assertFalse(user.has_usable_password())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_existing_mobile_user_is_logged_in_without_duplicate_account(self):
        user = User.objects.create_user(phone=self.phone)
        self.request_code()
        code = self.client.session["accounts_pending_otp_dev_code"]

        self.client.post(reverse("accounts:login"), {"action": "verify_code", "code": code})

        self.assertEqual(User.objects.filter(phone=self.phone).count(), 1)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_guest_cart_is_preserved_after_login_and_checkout_redirect(self):
        edition = self.create_edition(stock=2)
        self.client.post(reverse("cart:add", args=[edition.pk]))
        guest_cart = Cart.objects.get(session_key=self.client.session.session_key)

        checkout_response = self.client.get(reverse("orders:checkout"))
        self.assertRedirects(
            checkout_response,
            f'{reverse("accounts:login")}?next={reverse("orders:checkout")}',
        )

        self.request_code()
        code = self.client.session["accounts_pending_otp_dev_code"]
        response = self.client.post(
            reverse("accounts:login"),
            {"action": "verify_code", "code": code},
        )

        user = User.objects.get(phone=self.phone)
        self.assertRedirects(response, reverse("orders:checkout"))
        self.assertTrue(
            CartItem.objects.filter(
                cart__user=user,
                edition=edition,
                quantity=1,
            ).exists()
        )
        self.assertFalse(Cart.objects.filter(pk=guest_cart.pk, user__isnull=True).exists())

    def test_guest_cart_merges_with_an_existing_user_cart(self):
        edition = self.create_edition(stock=3)
        user = User.objects.create_user(phone=self.phone)
        user_cart = Cart.objects.create(user=user)
        CartItem.objects.create(cart=user_cart, edition=edition, quantity=1)

        self.client.post(reverse("cart:add", args=[edition.pk]))
        self.client.post(reverse("cart:add", args=[edition.pk]))
        guest_cart = Cart.objects.get(
            user__isnull=True,
            session_key=self.client.session.session_key,
        )
        self.request_code()
        code = self.client.session["accounts_pending_otp_dev_code"]
        self.client.post(
            reverse("accounts:login"),
            {"action": "verify_code", "code": code},
        )

        user_cart.refresh_from_db()
        self.assertEqual(user_cart.items.get(edition=edition).quantity, 3)
        self.assertFalse(Cart.objects.filter(pk=guest_cart.pk).exists())

    def test_wrong_code_increments_attempts_and_shows_retry_message(self):
        self.request_code()

        response = self.client.post(
            reverse("accounts:login"),
            {"action": "verify_code", "code": "000000"},
        )

        challenge = OTPChallenge.objects.get(phone=self.phone)
        self.assertEqual(challenge.attempts, 1)
        self.assertContains(response, "کد وارد شده صحیح نیست. لطفا دوباره تلاش کنید!")

    def test_expired_code_cannot_create_a_user(self):
        self.request_code()
        code = self.client.session["accounts_pending_otp_dev_code"]
        OTPChallenge.objects.filter(phone=self.phone).update(expires_at=timezone.now() - timedelta(seconds=1))

        response = self.client.post(
            reverse("accounts:login"),
            {"action": "verify_code", "code": code},
        )

        self.assertContains(response, "زمان اعتبار کد تمام شده است")
        self.assertFalse(User.objects.filter(phone=self.phone).exists())

    def test_footer_favorites_opens_profile_library_after_login(self):
        profile_url = reverse("accounts:profile")
        login_url = f'{reverse("accounts:login")}?next={profile_url}%23library'
        page = self.client.get(reverse("core:about"))
        self.assertContains(page, f'href="{login_url}">علاقه‌مندی‌ها</a>')

        self.client.get(login_url)
        self.request_code()
        response = self.client.post(
            reverse("accounts:login"),
            {"action": "verify_code", "code": self.client.session["accounts_pending_otp_dev_code"]},
        )
        self.assertRedirects(response, f"{profile_url}#library")
        page = self.client.get(reverse("core:about"))
        self.assertContains(page, f'href="{profile_url}#library">علاقه‌مندی‌ها</a>')

    def test_safe_next_url_is_preserved_through_verification(self):
        destination = reverse("catalog:list")
        self.client.get(reverse("accounts:login"), {"next": destination})
        self.request_code()
        code = self.client.session["accounts_pending_otp_dev_code"]

        response = self.client.post(
            reverse("accounts:login"),
            {"action": "verify_code", "code": code},
        )

        self.assertRedirects(response, destination)


class LogoutConfirmationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="reader@example.com",
            password="SafePassword98!",
            first_name="کتاب‌خوان",
        )
        self.client.force_login(self.user)

    def test_profile_renders_accessible_logout_confirmation_dialog(self):
        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, "data-logout-dialog", count=1)
        self.assertContains(response, 'aria-labelledby="logout-dialog-title"')
        self.assertContains(response, 'aria-describedby="logout-dialog-description"')
        self.assertContains(response, "برای خروج از حسابت اطمینان داری؟")
        self.assertContains(response, "data-logout-confirm")
        self.assertContains(response, "data-logout-cancel", count=2)

    def test_profile_renders_five_accessible_dashboard_tabs_with_info_active(self):
        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, 'role="tab"', count=5)
        self.assertContains(response, 'data-profile-tab="info"')
        self.assertContains(response, 'data-profile-tab="orders"')
        self.assertContains(response, 'data-profile-tab="library"')
        self.assertContains(response, 'data-profile-tab="addresses"')
        self.assertContains(response, 'data-profile-tab="reviews"')
        self.assertContains(response, 'data-profile-panel="info"')
        self.assertContains(response, 'aria-selected="true"', count=1)

    def test_profile_renders_jalali_birth_date_picker_with_gregorian_target(self):
        self.user.birth_date = date(1990, 3, 21)
        self.user.save(update_fields=["birth_date"])

        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, "data-birth-date-picker")
        self.assertContains(response, 'data-jdp-target-value-type="gregorian"')
        self.assertContains(response, 'value="1369/01/01"')
        self.assertContains(response, 'name="birth_date"')
        self.assertContains(response, 'type="hidden"')

    def test_profile_avatar_uses_a_compact_explicit_file_picker(self):
        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, "data-avatar-input")
        self.assertContains(response, "profile-avatar-button")
        self.assertContains(response, "انتخاب تصویر")
        self.assertContains(response, "data-avatar-filename")
        self.assertContains(response, 'type="file"')

    def test_profile_accepts_gregorian_value_from_jalali_picker(self):
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": self.user.first_name,
                "last_name": "",
                "phone": "",
                "birth_date": "1990-03-21",
            },
        )

        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.birth_date, date(1990, 3, 21))

    def test_logout_dialog_is_not_rendered_for_anonymous_users(self):
        self.client.logout()

        response = self.client.get(reverse("accounts:login"))

        self.assertNotContains(response, "data-logout-dialog")

    def test_confirmed_logout_post_still_logs_the_user_out(self):
        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("core:home"))
        self.assertNotIn("_auth_user_id", self.client.session)


class AddressFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="address@example.com", password="SafePassword98!")
        self.client.force_login(self.user)

    def test_address_form_uses_dependent_selects_and_accessible_default_switch(self):
        form = AddressForm()

        self.assertEqual(form.fields["province"].widget.input_type, "select")
        self.assertEqual(form.fields["city"].widget.input_type, "select")
        self.assertIn("disabled", form.fields["city"].widget.attrs)
        self.assertEqual(form.fields["is_default"].widget.attrs["role"], "switch")
        self.assertEqual(form.fields["phone"].widget.attrs["inputmode"], "numeric")
        self.assertEqual(form.fields["postal_code"].widget.attrs["inputmode"], "numeric")
        self.assertIn("data-numeric-input", form.fields["phone"].widget.attrs)
        self.assertIn("data-numeric-input", form.fields["postal_code"].widget.attrs)

    def test_selected_province_only_accepts_its_own_cities(self):
        valid_data = {
            "title": "خانه",
            "recipient_name": "کتاب‌خوان",
            "phone": "09121234567",
            "province": "تهران",
            "city": "تهران",
            "postal_code": "1234567890",
            "address": "خیابان کتاب",
        }
        invalid_data = {**valid_data, "city": "شیراز"}

        self.assertTrue(AddressForm(data=valid_data).is_valid())
        self.assertFalse(AddressForm(data=invalid_data).is_valid())

    def test_phone_and_postal_code_only_accept_digits_and_normalize_persian_digits(self):
        base_data = {
            "title": "خانه",
            "recipient_name": "کتاب‌خوان",
            "province": "تهران",
            "city": "تهران",
            "address": "خیابان کتاب",
        }
        persian_digit_form = AddressForm(
            data={**base_data, "phone": "۰۹۱۲۱۲۳۴۵۶۷", "postal_code": "۱۲۳۴۵۶۷۸۹۰"}
        )
        invalid_form = AddressForm(
            data={**base_data, "phone": "0912abc4567", "postal_code": "12345-7890"}
        )

        self.assertTrue(persian_digit_form.is_valid())
        self.assertEqual(persian_digit_form.cleaned_data["phone"], "09121234567")
        self.assertEqual(persian_digit_form.cleaned_data["postal_code"], "1234567890")
        self.assertFalse(invalid_form.is_valid())
        self.assertIn("شماره تماس باید فقط شامل عدد باشد.", invalid_form.errors["phone"])
        self.assertIn("کد پستی باید فقط شامل عدد باشد.", invalid_form.errors["postal_code"])

    def test_city_endpoint_returns_only_selected_province_cities(self):
        response = self.client.get(reverse("accounts:province_cities"), {"province": "فارس"})

        self.assertEqual(response.status_code, 200)
        self.assertIn("شیراز", response.json()["cities"])
        self.assertNotIn("تهران", response.json()["cities"])

    def test_valid_address_can_be_saved_with_selected_location(self):
        response = self.client.post(
            reverse("accounts:add_address"),
            {
                "title": "خانه",
                "recipient_name": "کتاب‌خوان",
                "phone": "09121234567",
                "province": "فارس",
                "city": "شیراز",
                "postal_code": "1234567890",
                "address": "خیابان کتاب",
                "is_default": "on",
            },
        )

        self.assertRedirects(response, f'{reverse("accounts:profile")}#addresses')
        self.assertTrue(Address.objects.filter(user=self.user, province="فارس", city="شیراز", is_default=True).exists())

    def test_profile_renders_edit_and_delete_actions_with_confirmation_dialog(self):
        address = Address.objects.create(
            user=self.user,
            title="خانه",
            recipient_name="کتاب‌خوان",
            phone="09121234567",
            province="تهران",
            city="تهران",
            postal_code="1234567890",
            address="خیابان کتاب",
        )

        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, f'?edit_address={address.pk}#addresses')
        self.assertContains(response, reverse("accounts:delete_address", args=[address.pk]))
        self.assertContains(response, "data-address-delete-form")
        self.assertContains(response, "data-address-delete-dialog", count=1)
        self.assertContains(response, 'aria-labelledby="address-delete-dialog-title"')

    def test_user_can_open_prefilled_edit_form_and_update_own_address(self):
        address = Address.objects.create(
            user=self.user,
            title="خانه",
            recipient_name="کتاب‌خوان",
            phone="09121234567",
            province="تهران",
            city="تهران",
            postal_code="1234567890",
            address="خیابان کتاب",
        )

        edit_page = self.client.get(reverse("accounts:profile"), {"edit_address": address.pk})
        response = self.client.post(
            reverse("accounts:edit_address", args=[address.pk]),
            {
                "title": "محل کار",
                "recipient_name": "کتاب‌خوان",
                "phone": "09121234567",
                "province": "فارس",
                "city": "شیراز",
                "postal_code": "1234567890",
                "address": "بلوار کتاب",
            },
        )

        self.assertContains(edit_page, 'value="خانه"')
        self.assertContains(edit_page, "ذخیره تغییرات")
        self.assertRedirects(response, f'{reverse("accounts:profile")}#addresses')
        address.refresh_from_db()
        self.assertEqual(address.title, "محل کار")
        self.assertEqual(address.city, "شیراز")
        self.assertEqual(address.address, "بلوار کتاب")

    def test_user_can_delete_own_address_only_with_post(self):
        address = Address.objects.create(
            user=self.user,
            title="خانه",
            recipient_name="کتاب‌خوان",
            phone="09121234567",
            province="تهران",
            city="تهران",
            postal_code="1234567890",
            address="خیابان کتاب",
        )

        get_response = self.client.get(reverse("accounts:delete_address", args=[address.pk]))
        post_response = self.client.post(reverse("accounts:delete_address", args=[address.pk]))

        self.assertEqual(get_response.status_code, 405)
        self.assertRedirects(post_response, f'{reverse("accounts:profile")}#addresses')
        self.assertFalse(Address.objects.filter(pk=address.pk).exists())

    def test_user_cannot_edit_or_delete_another_users_address(self):
        another_user = User.objects.create_user(email="other@example.com", password="SafePassword98!")
        address = Address.objects.create(
            user=another_user,
            title="خانه",
            recipient_name="کاربر دیگر",
            phone="09121111111",
            province="تهران",
            city="تهران",
            postal_code="1111111111",
            address="خیابان دیگر",
        )
        data = {
            "title": "تغییر غیرمجاز",
            "recipient_name": "کتاب‌خوان",
            "phone": "09121234567",
            "province": "فارس",
            "city": "شیراز",
            "postal_code": "1234567890",
            "address": "بلوار کتاب",
        }

        edit_response = self.client.post(reverse("accounts:edit_address", args=[address.pk]), data)
        delete_response = self.client.post(reverse("accounts:delete_address", args=[address.pk]))

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        address.refresh_from_db()
        self.assertEqual(address.title, "خانه")
