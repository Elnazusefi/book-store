from dataclasses import dataclass
import uuid

import requests
from django.conf import settings
from django.urls import reverse


class GatewayError(Exception):
    """A payment gateway error that is safe to show to the customer."""


@dataclass(frozen=True)
class PaymentRequest:
    authority: str
    url: str
    raw_response: dict


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    ref_id: str
    raw_response: dict


class SandboxGateway:
    def request(self, order, callback_url):
        authority = f"SANDBOX-{uuid.uuid4().hex}"
        return PaymentRequest(
            authority=authority,
            url=reverse("payments:sandbox", args=[authority]),
            raw_response={"code": 100, "sandbox": "local"},
        )

    def verify(self, payment, request):
        ok = request.GET.get("status") == "ok"
        return VerificationResult(
            ok=ok,
            ref_id=f"SIM-{uuid.uuid4().hex[:10].upper()}" if ok else "",
            raw_response={"status": request.GET.get("status"), "sandbox": "local"},
        )


class ZarinpalGateway:
    def __init__(self):
        host = "sandbox.zarinpal.com" if settings.ZARINPAL_SANDBOX else "api.zarinpal.com"
        self.base = f"https://{host}/pg/v4/payment"
        self.start_pay_base = (
            "https://sandbox.zarinpal.com/pg/StartPay"
            if settings.ZARINPAL_SANDBOX
            else "https://www.zarinpal.com/pg/StartPay"
        )

    @staticmethod
    def _amount(amount):
        return int(amount) * settings.ZARINPAL_AMOUNT_MULTIPLIER

    def _post(self, endpoint, payload):
        try:
            response = requests.post(
                f"{self.base}/{endpoint}.json",
                json=payload,
                timeout=settings.ZARINPAL_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            body = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise GatewayError("ارتباط با زرین‌پال برقرار نشد؛ لطفاً دوباره تلاش کنید.") from exc

        if not isinstance(body, dict):
            raise GatewayError("پاسخ نامعتبر از زرین‌پال دریافت شد.")
        return body

    @staticmethod
    def _error_message(body):
        errors = body.get("errors")
        if isinstance(errors, dict):
            return errors.get("message") or errors.get("code")
        if isinstance(errors, list) and errors:
            first = errors[0]
            return first.get("message") if isinstance(first, dict) else str(first)
        return None

    def request(self, order, callback_url):
        metadata = {"mobile": order.phone}
        if order.user.email:
            metadata["email"] = order.user.email
        payload = {
            "merchant_id": settings.ZARINPAL_MERCHANT_ID,
            "amount": self._amount(order.total),
            "callback_url": callback_url,
            "description": f"سفارش {order.number}",
            "metadata": metadata,
        }
        body = self._post("request", payload)
        data = body.get("data")
        if not isinstance(data, dict) or data.get("code") != 100 or not data.get("authority"):
            detail = self._error_message(body)
            suffix = f" ({detail})" if detail else ""
            raise GatewayError(f"زرین‌پال درخواست پرداخت را نپذیرفت{suffix}.")

        authority = data["authority"]
        return PaymentRequest(
            authority=authority,
            url=f"{self.start_pay_base}/{authority}",
            raw_response=body,
        )

    def verify(self, payment, request):
        payload = {
            "merchant_id": settings.ZARINPAL_MERCHANT_ID,
            "amount": self._amount(payment.amount),
            "authority": payment.authority,
        }
        body = self._post("verify", payload)
        data = body.get("data")
        if not isinstance(data, dict):
            detail = self._error_message(body)
            suffix = f" ({detail})" if detail else ""
            raise GatewayError(f"پاسخ تأیید پرداخت معتبر نبود{suffix}.")

        return VerificationResult(
            ok=data.get("code") in (100, 101),
            ref_id=str(data.get("ref_id") or ""),
            raw_response=body,
        )


def get_gateway():
    if settings.PAYMENT_GATEWAY == "sandbox":
        return SandboxGateway()
    if settings.PAYMENT_GATEWAY == "zarinpal":
        if not settings.ZARINPAL_MERCHANT_ID:
            raise GatewayError("شناسه پذیرنده زرین‌پال تنظیم نشده است.")
        return ZarinpalGateway()
    raise GatewayError("درگاه پرداخت انتخاب‌شده معتبر نیست.")
