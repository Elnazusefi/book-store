from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from orders.models import Order

from .gateways import GatewayError, get_gateway
from .models import Payment


@login_required
def start(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user, status="pending")
    callback_url = f"{settings.SITE_URL.rstrip('/')}{reverse('payments:callback')}"

    try:
        payment_request = get_gateway().request(order, callback_url)
    except GatewayError as exc:
        messages.error(request, str(exc))
        return redirect("orders:detail", number=order.number)

    Payment.objects.create(
        order=order,
        authority=payment_request.authority,
        amount=order.total,
        raw_response=payment_request.raw_response,
    )
    return redirect(payment_request.url)


@login_required
def sandbox(request, authority):
    payment = get_object_or_404(Payment, authority=authority, order__user=request.user)
    return render(request, "payments/sandbox.html", {"payment": payment})


@login_required
def callback(request):
    authority = request.GET.get("Authority") or request.GET.get("authority")
    payment = get_object_or_404(
        Payment.objects.select_related("order"),
        authority=authority,
        order__user=request.user,
    )
    if payment.status == "verified":
        return redirect("orders:detail", number=payment.order.number)

    callback_status = request.GET.get("Status") or request.GET.get("status")
    if callback_status and callback_status.lower() != "ok":
        payment.status = "failed"
        payment.raw_response = {"callback": dict(request.GET)}
        payment.save(update_fields=["status", "raw_response"])
        messages.error(request, "پرداخت لغو شد یا ناموفق بود؛ می‌توانید دوباره تلاش کنید.")
        return redirect("orders:detail", number=payment.order.number)

    try:
        result = get_gateway().verify(payment, request)
    except GatewayError as exc:
        messages.error(request, str(exc))
        return redirect("orders:detail", number=payment.order.number)

    with transaction.atomic():
        payment = Payment.objects.select_for_update().select_related("order").get(pk=payment.pk)
        if payment.status == "verified":
            return redirect("orders:detail", number=payment.order.number)

        payment.raw_response = result.raw_response
        if result.ok:
            payment.status = "verified"
            payment.ref_id = result.ref_id
            payment.verified_at = timezone.now()
            payment.save(update_fields=["status", "ref_id", "verified_at", "raw_response"])

            order = payment.order
            order.status = "paid"
            order.paid_at = timezone.now()
            order.save(update_fields=["status", "paid_at"])

            for item in order.items.select_related("edition").select_for_update(of=("edition",)):
                item.edition.stock -= item.quantity
                item.edition.sold_count += item.quantity
                item.edition.save(update_fields=["stock", "sold_count"])

            if hasattr(request.user, "cart"):
                request.user.cart.items.all().delete()
            messages.success(request, "پرداخت با موفقیت انجام شد.")
        else:
            payment.status = "failed"
            payment.save(update_fields=["status", "raw_response"])
            messages.error(request, "پرداخت تأیید نشد؛ دوباره تلاش کنید.")

    return redirect("orders:detail", number=payment.order.number)
