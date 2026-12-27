def site_context(request):
    from cart.services import get_cart
    from catalog.models import Category
    cart = get_cart(request, create=False)
    return {"nav_categories": Category.objects.all()[:8], "cart_count": cart.count if cart else 0}

