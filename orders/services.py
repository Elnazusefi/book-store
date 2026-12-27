from django.db import transaction
from .models import Order, OrderItem

@transaction.atomic
def create_order(user, cart, cleaned_data):
    items = list(cart.items.select_related("edition__work", "edition__publisher").select_for_update(of=("edition",)))
    if not items: raise ValueError("سبد خرید خالی است.")
    for item in items:
        if item.quantity > item.edition.stock: raise ValueError(f"موجودی «{item.edition.work.title_fa}» کافی نیست.")
    subtotal = sum(item.total for item in items); shipping = 0 if subtotal >= 1_000_000 else 70_000
    order = Order.objects.create(user=user, subtotal=subtotal, shipping_cost=shipping, total=subtotal + shipping, **cleaned_data)
    OrderItem.objects.bulk_create([OrderItem(order=order, edition=i.edition, title=i.edition.work.title_fa, publisher=i.edition.publisher.name, unit_price=i.edition.current_price, quantity=i.quantity) for i in items])
    return order

