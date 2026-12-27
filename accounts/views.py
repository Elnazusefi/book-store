import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .forms import AddressForm, OTPVerifyForm, PhoneRequestForm, ProfileForm
from .iran_locations import cities_for_province
from .models import Address, OTPChallenge, User
from .services import OTPDeliveryError, send_otp
from cart.services import merge_guest_cart
from orders.models import OrderItem
from payments.models import Payment


OTP_SESSION_KEY = "accounts_pending_otp_id"
OTP_DEV_CODE_KEY = "accounts_pending_otp_dev_code"
OTP_NEXT_KEY = "accounts_login_next"
OTP_VERIFY_STAGE = "verify"


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
    return forwarded or request.META.get("REMOTE_ADDR") or None


def _safe_next(request):
    candidate = request.GET.get("next") or request.POST.get("next")
    if candidate and url_has_allowed_host_and_scheme(candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return candidate
    return None


def _pending_challenge(request):
    challenge_id = request.session.get(OTP_SESSION_KEY)
    if not challenge_id:
        return None
    return OTPChallenge.objects.filter(pk=challenge_id, consumed_at__isnull=True).first()


def _clear_pending_otp(request):
    request.session.pop(OTP_SESSION_KEY, None)
    request.session.pop(OTP_DEV_CODE_KEY, None)


def _verification_url(request):
    route_name = request.resolver_match.url_name
    if route_name not in {"login", "signup"}:
        route_name = "login"
    return f"{reverse(f'accounts:{route_name}')}?stage={OTP_VERIFY_STAGE}"


def _issue_challenge(request, phone, form):
    now = timezone.now()
    latest = OTPChallenge.objects.filter(phone=phone).order_by("-created_at").first()
    if latest:
        wait_seconds = settings.OTP_RESEND_SECONDS - int((now - latest.created_at).total_seconds())
        if wait_seconds > 0:
            form.add_error("phone", f"برای ارسال دوباره کد، {wait_seconds} ثانیه صبر کنید.")
            return None

    hour_ago = now - timedelta(hours=1)
    if OTPChallenge.objects.filter(phone=phone, created_at__gte=hour_ago).count() >= settings.OTP_MAX_SENDS_PER_HOUR:
        form.add_error("phone", "تعداد درخواست‌ها بیش از حد مجاز است؛ یک ساعت دیگر دوباره تلاش کنید.")
        return None

    code = f"{secrets.randbelow(900000) + 100000:06d}"
    challenge = OTPChallenge.objects.create(
        phone=phone,
        code_hash=make_password(code),
        expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
        request_ip=_client_ip(request),
    )
    try:
        provider_message_id = send_otp(phone, code)
    except OTPDeliveryError as error:
        challenge.delete()
        message = str(error) if settings.DEBUG else "ارسال کد انجام نشد. کمی بعد دوباره تلاش کنید."
        form.add_error(None, message)
        return None
    if provider_message_id:
        challenge.provider_message_id = provider_message_id
        challenge.save(update_fields=["provider_message_id"])

    request.session[OTP_SESSION_KEY] = challenge.pk
    if settings.OTP_EXPOSE_CODE:
        request.session[OTP_DEV_CODE_KEY] = code
    else:
        request.session.pop(OTP_DEV_CODE_KEY, None)
    return challenge


def phone_auth(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    next_url = _safe_next(request)
    if next_url:
        request.session[OTP_NEXT_KEY] = next_url

    action = request.POST.get("action") if request.method == "POST" else None
    if action == "change_phone":
        _clear_pending_otp(request)
        return redirect("accounts:login")

    challenge = _pending_challenge(request)
    if request.method == "GET" and challenge and request.GET.get("stage") != OTP_VERIFY_STAGE:
        _clear_pending_otp(request)
        challenge = None

    phone_form = PhoneRequestForm()
    verify_form = OTPVerifyForm()

    if request.method == "POST" and action in {"request_code", "resend_code"}:
        request_data = request.POST.copy()
        if action == "resend_code" and challenge:
            request_data["phone"] = challenge.phone
        phone_form = PhoneRequestForm(request_data)
        if phone_form.is_valid():
            challenge = _issue_challenge(request, phone_form.cleaned_data["phone"], phone_form)
            if challenge:
                return redirect(_verification_url(request))

    elif request.method == "POST" and action == "verify_code":
        verify_form = OTPVerifyForm(request.POST)
        if not challenge:
            verify_form.add_error(None, "درخواست کد پیدا نشد؛ شماره موبایل را دوباره وارد کنید.")
        elif verify_form.is_valid():
            with transaction.atomic():
                challenge = OTPChallenge.objects.select_for_update().get(pk=challenge.pk)
                if challenge.is_expired:
                    verify_form.add_error("code", "زمان اعتبار کد تمام شده است؛ کد تازه‌ای بگیرید.")
                elif challenge.attempts >= settings.OTP_MAX_ATTEMPTS:
                    verify_form.add_error("code", "تعداد تلاش‌های ناموفق بیش از حد مجاز است؛ کد تازه‌ای بگیرید.")
                elif not challenge.matches(verify_form.cleaned_data["code"]):
                    challenge.attempts += 1
                    challenge.save(update_fields=["attempts"])
                    verify_form.add_error("code", "کد وارد شده صحیح نیست. لطفا دوباره تلاش کنید!")
                else:
                    challenge.consumed_at = timezone.now()
                    challenge.save(update_fields=["consumed_at"])
                    user, created = User.objects.get_or_create(phone=challenge.phone)
                    if created:
                        user.set_unusable_password()
                        user.save(update_fields=["password"])
                    merge_guest_cart(request, user)
                    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                    destination = request.session.pop(OTP_NEXT_KEY, None) or reverse("accounts:profile")
                    _clear_pending_otp(request)
                    messages.success(request, "با موفقیت وارد حساب شدید.")
                    return redirect(destination)

    challenge = _pending_challenge(request)
    remaining_seconds = 0
    if challenge:
        elapsed = int((timezone.now() - challenge.created_at).total_seconds())
        remaining_seconds = max(0, settings.OTP_RESEND_SECONDS - elapsed)
    context = {
        "stage": "verify" if challenge else "phone",
        "phone_form": phone_form,
        "verify_form": verify_form,
        "challenge": challenge,
        "remaining_seconds": remaining_seconds,
        "dev_code": request.session.get(OTP_DEV_CODE_KEY) if challenge and settings.OTP_EXPOSE_CODE else None,
        "next": request.session.get(OTP_NEXT_KEY, ""),
    }
    return render(request, "accounts/login.html", context)

@login_required
def profile(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == "POST" and form.is_valid(): form.save(); messages.success(request, "پروفایل به‌روزرسانی شد."); return redirect("accounts:profile")
    editing_address = None
    if request.GET.get("edit_address"):
        editing_address = get_object_or_404(
            Address,
            pk=request.GET["edit_address"],
            user=request.user,
        )
    context = {
        "form": form,
        "address_form": AddressForm(instance=editing_address),
        "editing_address": editing_address,
        "orders": request.user.orders.prefetch_related(
            Prefetch(
                "items",
                queryset=OrderItem.objects.select_related(
                    "edition__work",
                    "edition__publisher",
                ),
            ),
            Prefetch(
                "payments",
                queryset=Payment.objects.filter(status="verified").order_by("-verified_at", "-pk")[:1],
                to_attr="verified_payments",
            ),
        ).order_by("-created_at"),
        "library_items": request.user.wishlist_items.select_related(
            "edition", "edition__work", "edition__work__author", "edition__publisher"
        ),
        "addresses": request.user.addresses.order_by("-is_default", "id"),
        "user_reviews": request.user.reviews.select_related("work").order_by("-created_at"),
    }
    return render(request, "accounts/profile.html", context)

@login_required
@require_POST
def add_address(request):
    form = AddressForm(request.POST)
    if form.is_valid(): obj = form.save(commit=False); obj.user = request.user; obj.save(); messages.success(request, "نشانی ذخیره شد.")
    else: messages.error(request, "اطلاعات نشانی را بررسی کنید.")
    return redirect(f"{reverse('accounts:profile')}#addresses")


@login_required
@require_POST
def edit_address(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    form = AddressForm(request.POST, instance=address)
    if form.is_valid():
        form.save()
        messages.success(request, "نشانی با موفقیت ویرایش شد.")
    else:
        messages.error(request, "اطلاعات نشانی را بررسی کنید.")
        return redirect(f"{reverse('accounts:profile')}?edit_address={address.pk}#addresses")
    return redirect(f"{reverse('accounts:profile')}#addresses")


@login_required
@require_POST
def delete_address(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.delete()
    messages.success(request, "نشانی با موفقیت حذف شد.")
    return redirect(f"{reverse('accounts:profile')}#addresses")


@login_required
def province_cities(request):
    province = request.GET.get("province", "").strip()
    return JsonResponse({"cities": cities_for_province(province)})

