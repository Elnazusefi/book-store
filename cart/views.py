from django.contrib import messages
from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from catalog.models import Edition
from .models import CartItem
from .services import get_cart

def detail(request): return render(request, "cart/detail.html", {"cart": get_cart(request)})

def add(request, edition_id):
    if request.method != "POST": return redirect("catalog:list")
    edition = get_object_or_404(Edition, pk=edition_id, is_active=True)
    if not edition.is_available: messages.error(request, "این نسخه در حال حاضر موجود نیست."); return redirect(edition.work.get_absolute_url())
    cart = get_cart(request); item, created = CartItem.objects.get_or_create(cart=cart, edition=edition, defaults={"quantity": 1})
    if not created:
        if item.quantity >= edition.stock: messages.info(request, "حداکثر موجودی این کتاب در سبد شماست.")
        else: item.quantity += 1; item.save(update_fields=["quantity"]); messages.success(request, "کتاب به سبد خرید اضافه شد.")
    else: messages.success(request, "کتاب به سبد خرید اضافه شد.")
    return redirect(request.POST.get("next") or "cart:detail")

def update(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart=get_cart(request))
    if request.method == "POST":
        try: quantity = max(1, min(int(request.POST.get("quantity", 1)), item.edition.stock))
        except ValueError: quantity = 1
        item.quantity = quantity
        item.save(update_fields=["quantity"])

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({
                "quantity": item.quantity,
                "item_total": int(item.total),
                "cart_total": int(item.cart.total),
                "cart_count": item.cart.count,
                "message": "سبد خرید به‌روزرسانی شد.",
            })

        messages.success(request, "سبد خرید به‌روزرسانی شد.")
    return redirect("cart:detail")

def remove(request, item_id):
    if request.method == "POST": get_object_or_404(CartItem, pk=item_id, cart=get_cart(request)).delete(); messages.success(request, "کتاب از سبد حذف شد.")
    return redirect("cart:detail")

