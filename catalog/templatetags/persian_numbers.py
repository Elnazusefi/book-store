import datetime
import re

from django import template
from django.utils import timezone


register = template.Library()

PERSIAN_NUMBER_TRANSLATION = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
ASCII_NUMBER_TRANSLATION = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
JALALI_MONTH_NAMES = (
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
)


def _gregorian_to_jalali(year, month, day):
    gregorian_month_days = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    gregorian_year = year - 1600
    gregorian_month = month - 1
    gregorian_day = day - 1

    gregorian_day_number = (
        365 * gregorian_year
        + (gregorian_year + 3) // 4
        - (gregorian_year + 99) // 100
        + (gregorian_year + 399) // 400
    )
    gregorian_day_number += sum(gregorian_month_days[:gregorian_month])
    if gregorian_month > 1 and (
        gregorian_year % 4 == 0
        and (gregorian_year % 100 != 0 or gregorian_year % 400 == 0)
    ):
        gregorian_day_number += 1
    gregorian_day_number += gregorian_day

    jalali_day_number = gregorian_day_number - 79
    jalali_cycles, jalali_day_number = divmod(jalali_day_number, 12053)
    jalali_year = 979 + 33 * jalali_cycles
    four_year_cycles, jalali_day_number = divmod(jalali_day_number, 1461)
    jalali_year += 4 * four_year_cycles

    if jalali_day_number >= 366:
        extra_years, jalali_day_number = divmod(jalali_day_number - 1, 365)
        jalali_year += extra_years

    if jalali_day_number < 186:
        jalali_month, jalali_day = divmod(jalali_day_number, 31)
    else:
        jalali_month, jalali_day = divmod(jalali_day_number - 186, 30)
        jalali_month += 6

    return jalali_year, jalali_month + 1, jalali_day + 1


@register.filter
def persian_digits(value):
    if value is None:
        return ""
    localized = str(value).translate(PERSIAN_NUMBER_TRANSLATION)
    localized = re.sub(r"(?<=[۰-۹])\.(?=[۰-۹])", "٫", localized)
    return re.sub(r"(?<=[۰-۹]),(?=[۰-۹])", "٬", localized)


@register.filter
def persian_price(value):
    if value is None:
        return ""
    return persian_digits(f"{value:,.0f}")


@register.filter
def minute_countdown(value):
    try:
        total_seconds = max(0, int(value))
    except (TypeError, ValueError):
        total_seconds = 0

    minutes, seconds = divmod(total_seconds, 60)
    return persian_digits(f"{minutes:02d}:{seconds:02d}")


@register.filter
def persian_phone(value):
    normalized = str(value or "").translate(ASCII_NUMBER_TRANSLATION)
    digits = re.sub(r"\D", "", normalized)
    if len(digits) == 11:
        digits = f"{digits[:4]}-{digits[4:7]}-{digits[7:]}"
    return persian_digits(digits)


@register.filter
def truncate_words(value, limit=24):
    if value is None:
        return ""

    try:
        limit = max(0, int(limit))
    except (TypeError, ValueError):
        limit = 24

    words = str(value).split()
    if len(words) <= limit:
        return " ".join(words)
    return f"{' '.join(words[:limit])}..."


@register.filter
def jalali_datetime(value):
    if value is None:
        return ""

    if timezone.is_aware(value):
        value = timezone.localtime(value)

    year, month, day = _gregorian_to_jalali(value.year, value.month, value.day)
    formatted = f"{year:04d}/{month:02d}/{day:02d}، ساعت {value:%H:%M}"
    return persian_digits(formatted)


@register.filter
def jalali_date(value):
    if value is None:
        return ""

    if timezone.is_aware(value):
        value = timezone.localtime(value)

    year, month, day = _gregorian_to_jalali(value.year, value.month, value.day)
    return persian_digits(f"{day} {JALALI_MONTH_NAMES[month - 1]} {year}")


@register.filter
def jalali_numeric(value):
    """Return a Gregorian date as a numeric Jalali value for form controls."""
    if not value:
        return ""

    if isinstance(value, str):
        try:
            value = datetime.date.fromisoformat(value)
        except ValueError:
            return ""

    year, month, day = _gregorian_to_jalali(value.year, value.month, value.day)
    return f"{year:04d}/{month:02d}/{day:02d}"
