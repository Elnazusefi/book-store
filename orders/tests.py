from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from cart.models import Cart, CartItem
from catalog.models import Edition

from .models import Order


class CheckoutInitialDataTests(TestCase):
    fixtures = ["demo_data.json"]

    def setUp(self):
        self.user = User.objects.create_user(
            phone="09120000000",
            email="user@example.com",
            first_name="کاربر",
            last_name="آزمایشی",
        )
        self.client.force_login(self.user)
        self.edition = Edition.objects.filter(stock__gte=2).first()
        self.cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=self.cart, edition=self.edition, quantity=1)

    def create_order(self, status, **overrides):
        data = {
            "user": self.user,
            "status": status,
            "recipient_name": "گیرنده قبلی",
            "phone": "09121111111",
            "email": "previous@example.com",
            "province": "تهران",
            "city": "تهران",
            "postal_code": "1111111111",
            "address": "نشانی سفارش موفق قبلی",
            "notes": "",
            "subtotal": 100_000,
            "shipping_cost": 70_000,
            "total": 170_000,
        }
        data.update(overrides)
        return Order.objects.create(**data)

    def test_checkout_is_prefilled_from_latest_successful_order(self):
        older_order = self.create_order(
            "paid",
            recipient_name="گیرنده قدیمی‌تر",
            address="نشانی قدیمی‌تر",
            paid_at=timezone.now() - timedelta(days=2),
        )
        latest_order = self.create_order(
            "delivered",
            recipient_name="گیرنده آخرین سفارش",
            phone="09122222222",
            email="latest@example.com",
            province="فارس",
            city="شیراز",
            postal_code="2222222222",
            address="نشانی آخرین سفارش موفق",
            paid_at=timezone.now() - timedelta(days=1),
        )
        self.create_order(
            "pending",
            recipient_name="سفارش ناموفق جدیدتر",
            address="این نشانی نباید نمایش داده شود",
        )

        response = self.client.get(reverse("orders:checkout"))

        form = response.context["form"]
        self.assertEqual(form.initial["recipient_name"], latest_order.recipient_name)
        self.assertEqual(form.initial["phone"], latest_order.phone)
        self.assertEqual(form.initial["email"], latest_order.email)
        self.assertEqual(form.initial["province"], latest_order.province)
        self.assertEqual(form.initial["city"], latest_order.city)
        self.assertEqual(form.initial["postal_code"], latest_order.postal_code)
        self.assertEqual(form.initial["address"], latest_order.address)
        self.assertNotIn("notes", form.initial)
        self.assertNotEqual(form.initial["address"], older_order.address)

    def test_prefilled_delivery_information_remains_editable(self):
        self.create_order("paid", paid_at=timezone.now())
        edited_data = {
            "recipient_name": "گیرنده جدید",
            "phone": "09123333333",
            "email": "new@example.com",
            "province": "اصفهان",
            "city": "اصفهان",
            "postal_code": "3333333333",
            "address": "نشانی ویرایش‌شده برای سفارش جدید",
            "notes": "لطفاً قبل از ارسال تماس بگیرید.",
        }

        response = self.client.post(reverse("orders:checkout"), edited_data)

        self.assertEqual(response.status_code, 302)
        new_order = self.user.orders.filter(status="pending").latest("created_at")
        for field, value in edited_data.items():
            self.assertEqual(getattr(new_order, field), value)

    def test_email_and_notes_are_optional(self):
        response = self.client.get(reverse("orders:checkout"))
        form = response.context["form"]

        self.assertFalse(form.fields["email"].required)
        self.assertFalse(form.fields["notes"].required)
        self.assertEqual(
            form.fields["notes"].widget.attrs["placeholder"],
            "یادداشت ها درباره سفارش شما",
        )
        self.assertContains(response, 'placeholder="یادداشت ها درباره سفارش شما"')
        self.assertContains(response, 'class="grid gap-5 lg:grid-cols-2" data-checkout-fields')
        self.assertContains(response, 'class="lg:col-span-2" data-field-container', count=2)

    def test_new_order_number_is_six_nonzero_digits(self):
        order = self.create_order("pending")

        self.assertRegex(order.number, r"^[1-9]{6}$")
