from django import forms
from django.core.exceptions import ValidationError
import re
from .iran_locations import cities_for_province, province_choices
from .models import Address, User

PERSIAN_AND_ARABIC_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def clean_numeric_value(value, label):
    normalized = str(value).translate(PERSIAN_AND_ARABIC_DIGITS)
    if not normalized.isascii() or not normalized.isdigit():
        raise ValidationError(f"{label} باید فقط شامل عدد باشد.")
    return normalized

REQUIRED_PHONE_MESSAGE = "وارد کردن شماره موبایل الزامی است."
INVALID_PHONE_MESSAGE = "شماره موبایل را به‌صورت ۰۹xxxxxxxxx وارد کنید."
REQUIRED_OTP_MESSAGE = "کد تأیید را وارد کنید."
INVALID_OTP_MESSAGE = "کد تأیید باید ۶ رقم باشد."


def normalize_mobile(value):
    normalized = str(value or "").translate(PERSIAN_AND_ARABIC_DIGITS)
    normalized = re.sub(r"[\s\-()]", "", normalized)
    if normalized.startswith("+98"):
        normalized = "0" + normalized[3:]
    elif normalized.startswith("0098"):
        normalized = "0" + normalized[4:]
    elif normalized.startswith("98") and len(normalized) == 12:
        normalized = "0" + normalized[2:]
    if not re.fullmatch(r"09\d{9}", normalized):
        raise ValidationError(INVALID_PHONE_MESSAGE)
    return normalized

class StyledFormMixin:
    def _style(self):
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
            if getattr(field.widget, "input_type", None) == "password":
                field.widget.attrs["class"] += " auth-password-input"

class PhoneRequestForm(StyledFormMixin, forms.Form):
    phone = forms.CharField(
        label="شماره موبایل",
        max_length=16,
        error_messages={"required": REQUIRED_PHONE_MESSAGE},
        widget=forms.TextInput(attrs={
            "inputmode": "tel",
            "autocomplete": "tel",
            "placeholder": "۰۹۱۲۱۲۳۴۵۶۷",
            "dir": "ltr",
            "data-numeric-input": "",
            "data-validation-kind": "phone",
            "data-validate-on-input": "",
        }),
    )

    def clean_phone(self):
        return normalize_mobile(self.cleaned_data["phone"])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class OTPVerifyForm(StyledFormMixin, forms.Form):
    code = forms.CharField(
        label="کد تأیید",
        min_length=6,
        max_length=6,
        error_messages={"required": REQUIRED_OTP_MESSAGE, "min_length": INVALID_OTP_MESSAGE, "max_length": INVALID_OTP_MESSAGE},
        widget=forms.TextInput(attrs={
            "inputmode": "numeric",
            "autocomplete": "one-time-code",
            "placeholder": "------",
            "dir": "ltr",
            "data-numeric-input": "",
            "data-otp-code": "",
            "data-validation-kind": "otp",
            "data-validate-on-input": "",
            "class": "form-control otp-code-input",
        }),
    )

    def clean_code(self):
        code = str(self.cleaned_data["code"]).translate(PERSIAN_AND_ARABIC_DIGITS)
        if not re.fullmatch(r"\d{6}", code):
            raise ValidationError(INVALID_OTP_MESSAGE)
        return code

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()

class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "birth_date", "avatar")
        widgets = {
            "birth_date": forms.HiddenInput(attrs={"data-birth-date-value": ""})
        }

    def __init__(self, *args, **kwargs): super().__init__(*args, **kwargs); self._style()

class AddressForm(StyledFormMixin, forms.ModelForm):
    province = forms.ChoiceField(
        label="استان",
        choices=(),
        widget=forms.Select(attrs={"autocomplete": "address-level1"}),
    )
    city = forms.ChoiceField(
        label="شهر",
        choices=(),
        widget=forms.Select(attrs={"autocomplete": "address-level2", "disabled": True}),
    )

    class Meta:
        model = Address
        exclude = ("user",)
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3, "autocomplete": "street-address"}),
            "phone": forms.TextInput(
                attrs={
                    "inputmode": "numeric",
                    "pattern": "[0-9۰-۹٠-٩]*",
                    "autocomplete": "tel",
                    "data-numeric-input": "",
                }
            ),
            "postal_code": forms.TextInput(
                attrs={
                    "inputmode": "numeric",
                    "pattern": "[0-9۰-۹٠-٩]*",
                    "autocomplete": "postal-code",
                    "data-numeric-input": "",
                }
            ),
            "is_default": forms.CheckboxInput(
                attrs={"class": "address-default-input", "role": "switch"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["province"].choices = [("", "استان را انتخاب کنید")] + province_choices()

        selected_province = self.data.get("province") if self.is_bound else self.initial.get("province")
        if not selected_province and self.instance and self.instance.pk:
            selected_province = self.instance.province

        selected_cities = cities_for_province(selected_province)
        self.fields["city"].choices = [("", "ابتدا استان را انتخاب کنید")] + [
            (city, city) for city in selected_cities
        ]
        if selected_province:
            self.fields["city"].widget.attrs.pop("disabled", None)
            self.fields["city"].choices[0] = ("", "شهر را انتخاب کنید")

        self._style()

    def clean_phone(self):
        return clean_numeric_value(self.cleaned_data["phone"], "شماره تماس")

    def clean_postal_code(self):
        return clean_numeric_value(self.cleaned_data["postal_code"], "کد پستی")

