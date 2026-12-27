from django.db import transaction

from .models import Cart, CartItem

def get_cart(request, create=True):
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
        if not cart and create: cart = Cart.objects.create(user=request.user)
        return cart
    if not request.session.session_key:
        if not create: return None
        request.session.create()
    cart = Cart.objects.filter(user__isnull=True, session_key=request.session.session_key).first()
    if not cart and create: cart = Cart.objects.create(session_key=request.session.session_key)
    return cart


@transaction.atomic
def merge_guest_cart(request, user):
    """Move the cart created for this browser session into ``user``'s cart."""
    session_key = request.session.session_key
    if not session_key:
        return Cart.objects.filter(user=user).first()

    guest_cart = (
        Cart.objects.select_for_update()
        .filter(user__isnull=True, session_key=session_key)
        .first()
    )
    if not guest_cart:
        return Cart.objects.filter(user=user).first()

    user_cart = Cart.objects.select_for_update().filter(user=user).first()
    if not user_cart:
        guest_cart.user = user
        guest_cart.session_key = ""
        guest_cart.save(update_fields=["user", "session_key", "updated_at"])
        return guest_cart

    user_items = {
        item.edition_id: item
        for item in user_cart.items.select_for_update().select_related("edition")
    }
    guest_items = guest_cart.items.select_for_update().select_related("edition")

    for guest_item in guest_items:
        user_item = user_items.get(guest_item.edition_id)
        if user_item:
            combined_quantity = user_item.quantity + guest_item.quantity
            if guest_item.edition.stock > 0:
                combined_quantity = min(combined_quantity, guest_item.edition.stock)
            user_item.quantity = combined_quantity
            user_item.save(update_fields=["quantity"])
        else:
            CartItem.objects.create(
                cart=user_cart,
                edition_id=guest_item.edition_id,
                quantity=guest_item.quantity,
            )

    guest_cart.delete()
    return user_cart

