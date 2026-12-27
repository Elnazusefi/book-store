from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from cart.services import get_cart
from .forms import CheckoutForm
from .models import Order
from .services import create_order

DELIVERY_FIELDS = ("recipient_name", "phone", "province", "city", "postal_code", "address")
SUCCESSFUL_ORDER_STATUSES = ("paid", "processing", "shipped", "delivered")


def _checkout_initial(user):
    initial = {
        "recipient_name": user.get_full_name(),
        "phone": user.phone,
        "email": user.email,
    }
    last_successful_order = (
        user.orders.filter(status__in=SUCCESSFUL_ORDER_STATUSES)
        .order_by("-paid_at", "-created_at")
        .first()
    )
    if last_successful_order:
        initial.update({field: getattr(last_successful_order, field) for field in DELIVERY_FIELDS})
        initial["email"] = last_successful_order.email or user.email
        return initial

    default_address = user.addresses.filter(is_default=True).first()
    if default_address:
        initial.update({field: getattr(default_address, field) for field in DELIVERY_FIELDS})
    return initial


@login_required
def checkout(request):
    cart = get_cart(request)
    if not cart.items.exists(): messages.info(request, "سبد خرید شما خالی است."); return redirect("cart:detail")
    form = CheckoutForm(request.POST or None, initial=_checkout_initial(request.user))
    if request.method == "POST" and form.is_valid():
        try: order = create_order(request.user, cart, form.cleaned_data); return redirect("payments:start", order_id=order.id)
        except ValueError as exc: messages.error(request, str(exc))
    return render(request, "orders/checkout.html", {"form": form, "cart": cart})

@login_required
def detail(request, number): return render(request, "orders/detail.html", {"order": get_object_or_404(Order.objects.prefetch_related("items"), number=number, user=request.user)})

