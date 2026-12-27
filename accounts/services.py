import json
import logging
import re

import requests
from django.conf import settings


logger = logging.getLogger(__name__)


class OTPDeliveryError(Exception):
    pass


MELIPAYAMAK_SEND_OTP_URL = "https://rest.payamak-panel.com/api/SendSMS/SendOtp"
MELIPAYAMAK_BASE_SERVICE_URL = "https://rest.payamak-panel.com/api/SendSMS/BaseServiceNumber"
MELIPAYAMAK_USER_NUMBERS_URL = "https://rest.payamak-panel.com/api/SendSMS/GetUserNumbers"
MELIPAYAMAK_ERRORS = {
    "-111": "آی‌پی درخواست‌کننده در پنل مجاز نیست.",
    "-110": "پنل استفاده از API Key را الزامی کرده است.",
    "-109": "باید آی‌پی مجاز وب‌سرویس در پنل تنظیم شود.",
    "-108": "آی‌پی به‌دلیل تلاش‌های ناموفق مسدود شده است.",
    "0": "نام کاربری یا API Key صحیح نیست.",
    "2": "اعتبار پنل برای ارسال پیامک کافی نیست.",
    "3": "محدودیت ارسال روزانه پنل فعال شده است.",
    "4": "حجم ارسال از محدودیت پنل بیشتر است.",
    "5": "شماره فرستنده معتبر نیست.",
    "6": "سامانه ملی‌پیامک در حال به‌روزرسانی است.",
    "9": "ارسال از این خط عمومی از طریق وب‌سرویس ممکن نیست.",
    "10": "حساب ملی‌پیامک فعال نیست.",
    "11": "پیامک ارسال نشد.",
    "12": "مدارک حساب ملی‌پیامک کامل نیست.",
    "16": "شماره گیرنده پیدا نشد.",
    "17": "متن پیامک خالی است.",
    "18": "شماره گیرنده معتبر نیست.",
    "35": "شماره گیرنده در فهرست سیاه مخابراتی است.",
}


def _melipayamak_result(response):
    try:
        payload = response.json()
    except ValueError:
        payload = response.text.strip().strip('"')
    if isinstance(payload, dict):
        for key in ("Value", "value", "ReturnValue", "returnValue"):
            if key in payload:
                return str(payload[key]).strip()
        raise OTPDeliveryError("پاسخ ملی‌پیامک قابل تشخیص نبود.")
    return str(payload).strip().strip('"')


def _discover_sender_number():
    try:
        response = requests.post(
            MELIPAYAMAK_USER_NUMBERS_URL,
            data={
                "UserName": settings.MELIPAYAMAK_USERNAME,
                "PassWord": settings.MELIPAYAMAK_API_KEY,
            },
            timeout=settings.MELIPAYAMAK_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as error:
        logger.warning(
            "Could not retrieve Melipayamak sender numbers: %s", error
        )
        raise OTPDeliveryError("دریافت شماره فرستنده از ملی‌پیامک انجام نشد.") from error

    if isinstance(payload, dict):
        status_source = payload.get("MyBase") if isinstance(payload.get("MyBase"), dict) else payload
        status = status_source.get("RetStatus", status_source.get("retStatus"))
        if status is not None and str(status) not in {"1", "200"}:
            detail = status_source.get("StrRetStatus") or status_source.get("strRetStatus") or "پاسخ ناموفق"
            raise OTPDeliveryError(f"دریافت شماره فرستنده ناموفق بود: {detail}")
        value = payload.get("Data", payload.get("data", payload.get("Value", payload.get("value", ""))))
    else:
        value = payload

    if isinstance(value, str):
        try:
            decoded = json.loads(value)
            value = decoded
        except (TypeError, ValueError):
            pass

    candidates = []
    if isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, dict):
                candidates.extend(str(item.get(key, "")) for key in ("Number", "number", "Value", "value"))
            else:
                candidates.append(str(item))
    elif isinstance(value, dict):
        candidates.extend(str(item) for item in value.values())
    else:
        candidates.append(str(value))

    for candidate in candidates:
        matches = re.findall(r"\d{4,20}", candidate)
        if matches:
            sender = matches[0]
            logger.info("Using Melipayamak sender ending in %s", sender[-4:])
            return sender
    raise OTPDeliveryError("هیچ شماره فرستنده فعالی در پنل ملی‌پیامک پیدا نشد.")


def _send_with_melipayamak(phone, code):
    required = {
        "MELIPAYAMAK_USERNAME": settings.MELIPAYAMAK_USERNAME,
        "MELIPAYAMAK_API_KEY": settings.MELIPAYAMAK_API_KEY,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise OTPDeliveryError(f"تنظیمات {', '.join(missing)} در فایل .env کامل نشده است.")

    body_id = str(settings.MELIPAYAMAK_OTP_BODY_ID).strip()
    if body_id and not body_id.isdigit():
        raise OTPDeliveryError("MELIPAYAMAK_OTP_BODY_ID باید یک شناسه عددی معتبر باشد.")

    if body_id:
        url = MELIPAYAMAK_BASE_SERVICE_URL
        payload = {
            "username": settings.MELIPAYAMAK_USERNAME,
            "password": settings.MELIPAYAMAK_API_KEY,
            "text": code,
            "to": phone,
            "bodyId": body_id,
        }
        operation = "BaseServiceNumber"
    else:
        sender = settings.MELIPAYAMAK_FROM or _discover_sender_number()
        url = MELIPAYAMAK_SEND_OTP_URL
        payload = {
            "username": settings.MELIPAYAMAK_USERNAME,
            "password": settings.MELIPAYAMAK_API_KEY,
            "to": phone,
            "from": sender,
            "code": code,
        }
        operation = "SendOtp"

    try:
        response = requests.post(
            url,
            data=payload,
            timeout=settings.MELIPAYAMAK_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        logger.warning("Melipayamak %s request failed: %s", operation, error)
        raise OTPDeliveryError("ارتباط با ملی‌پیامک برقرار نشد.") from error

    result = _melipayamak_result(response)
    if result in MELIPAYAMAK_ERRORS:
        raise OTPDeliveryError(MELIPAYAMAK_ERRORS[result])
    if not result.lstrip("-").isdigit() or result.startswith("-"):
        raise OTPDeliveryError("پاسخ نامعتبر از ملی‌پیامک دریافت شد.")
    masked_phone = f"***{phone[-4:]}"
    logger.info("Melipayamak accepted OTP for %s with recId %s", masked_phone, result)
    return result


def send_otp(phone, code):
    """Deliver an OTP through the configured backend.

    OTP_LOG_CODE may expose the code in development only. A production backend
    must be configured explicitly so a deployment can never pretend that a code
    was sent.
    """
    if settings.OTP_LOG_CODE:
        logger.warning("Development OTP for ***%s: %s", phone[-4:], code)

    backend = settings.OTP_BACKEND
    if backend == "console":
        result = ""
    elif backend == "melipayamak":
        try:
            result = _send_with_melipayamak(phone, code)
        except OTPDeliveryError:
            if not settings.OTP_LOG_CODE:
                raise
            logger.warning(
                "Melipayamak delivery failed; keeping the development OTP active"
            )
            result = ""
    else:
        raise OTPDeliveryError(f"OTP backend '{backend}' is not configured.")
    return result
