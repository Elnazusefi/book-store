from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

import requests
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from orders.models import Order

from .gateways import (
    GatewayError,
    PaymentRequest,
    VerificationResult,
    ZarinpalGateway,
)
from .models import Payment


@override_settings(
    ZARINPAL_SANDBOX=True,
    ZARINPAL_MERCHANT_ID="1344b5d4-0048-11e8-94db-005056a205be",
    ZARINPAL_AMOUNT_MULTIPLIER=10,
    ZARINPAL_TIMEOUT_SECONDS=15,
)
class ZarinpalGatewayTests(SimpleTestCase):
    @patch("payments.gateways.requests.post")
    def test_request_uses_sandbox_and_converts_toman_to_rial(self, post):
        response = Mock()
        response.json.return_value = {
            "data": {"code": 100, "authority": "A000000000000000000000000000000001"},
            "errors": [],
        }
        post.return_value = response
        order = SimpleNamespace(
            total=Decimal("125000"),
            number="EL123",
            phone="09120000000",
            user=SimpleNamespace(email="buyer@example.com"),
        )

        result = ZarinpalGateway().request(order, "http://127.0.0.1:8000/payment/callback/")

        self.assertEqual(result.authority, "A000000000000000000000000000000001")
        self.assertTrue(result.url.startswith("https://sandbox.zarinpal.com/pg/StartPay/"))
        post.assert_called_once_with(
            "https://sandbox.zarinpal.com/pg/v4/payment/request.json",
            json={
                "merchant_id": "1344b5d4-0048-11e8-94db-005056a205be",
                "amount": 1_250_000,
                "callback_url": "http://127.0.0.1:8000/payment/callback/",
                "description": "سفارش EL123",
                "metadata": {"mobile": "09120000000", "email": "buyer@example.com"},
            },
            timeout=15,
        )

    @patch("payments.gateways.requests.post", side_effect=requests.ConnectionError)
    def test_network_error_becomes_safe_gateway_error(self, post):
        order = SimpleNamespace(
            total=Decimal("1000"),
            number="EL123",
            phone="09120000000",
            user=SimpleNamespace(email=""),
        )

        with self.assertRaisesMessage(GatewayError, "ارتباط با زرین‌پال برقرار نشد"):
            ZarinpalGateway().request(order, "http://127.0.0.1:8000/payment/callback/")


@override_settings(PAYMENT_GATEWAY="zarinpal", SITE_URL="http://127.0.0.1:8000")
class PaymentViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            phone="09120000000",
            email="buyer@example.com",
            password="test-password",
        )
        self.client.force_login(self.user)
        self.order = Order.objects.create(
            user=self.user,
            recipient_name="خریدار",
            phone="09120000000",
            province="تهران",
            city="تهران",
            postal_code="1234567890",
            address="نشانی آزمایشی",
            subtotal=100_000,
            shipping_cost=70_000,
            total=170_000,
        )

    @patch("payments.views.get_gateway")
    def test_start_creates_payment_and_redirects(self, get_gateway):
        get_gateway.return_value.request.return_value = PaymentRequest(
            authority="A0001",
            url="https://sandbox.zarinpal.com/pg/StartPay/A0001",
            raw_response={"data": {"code": 100, "authority": "A0001"}},
        )

        response = self.client.get(reverse("payments:start", args=[self.order.pk]))

        self.assertRedirects(
            response,
            "https://sandbox.zarinpal.com/pg/StartPay/A0001",
            fetch_redirect_response=False,
        )
        payment = Payment.objects.get(authority="A0001")
        self.assertEqual(payment.amount, self.order.total)
        get_gateway.return_value.request.assert_called_once_with(
            self.order,
            "http://127.0.0.1:8000/payment/callback/",
        )

    @patch("payments.views.get_gateway")
    def test_successful_callback_verifies_payment_and_order(self, get_gateway):
        payment = Payment.objects.create(
            order=self.order,
            authority="A0002",
            amount=self.order.total,
        )
        get_gateway.return_value.verify.return_value = VerificationResult(
            ok=True,
            ref_id="987654321",
            raw_response={"data": {"code": 100, "ref_id": 987654321}},
        )

        response = self.client.get(
            reverse("payments:callback"),
            {"Authority": payment.authority, "Status": "OK"},
        )

        self.assertRedirects(response, reverse("orders:detail", args=[self.order.number]))
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, "verified")
        self.assertEqual(payment.ref_id, "987654321")
        self.assertEqual(self.order.status, "paid")

    @patch("payments.views.get_gateway")
    def test_cancelled_callback_does_not_call_verify(self, get_gateway):
        payment = Payment.objects.create(
            order=self.order,
            authority="A0003",
            amount=self.order.total,
        )

        self.client.get(
            reverse("payments:callback"),
            {"Authority": payment.authority, "Status": "NOK"},
        )

        payment.refresh_from_db()
        self.assertEqual(payment.status, "failed")
        get_gateway.return_value.verify.assert_not_called()
