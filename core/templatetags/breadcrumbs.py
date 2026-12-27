from django import template
from django.urls import reverse


register = template.Library()


@register.inclusion_tag("partials/breadcrumbs.html", takes_context=True)
def breadcrumbs(context):
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    view_name = getattr(match, "view_name", "")

    if not view_name or view_name == "core:home":
        return {"items": []}

    items = [{"label": "خانه", "url": reverse("core:home"), "icon": "house"}]
    current_label = None

    if view_name == "core:about":
        current_label = "درباره ما"
    elif view_name == "core:contact":
        current_label = "تماس با ما"
    elif view_name == "accounts:login":
        current_label = "ورود به حساب"
    elif view_name == "accounts:signup":
        current_label = "ثبت‌نام"
    elif view_name == "accounts:profile":
        current_label = "حساب من"
    elif view_name == "catalog:list":
        current_label = "همه کتاب‌ها"
    elif view_name == "catalog:publisher":
        items.append({"label": "کتاب‌ها", "url": reverse("catalog:list")})
        publisher = context.get("publisher")
        current_label = getattr(publisher, "name", "کتاب‌های ناشر")
    elif view_name == "catalog:detail":
        items.append({"label": "کتاب‌ها", "url": reverse("catalog:list")})
        work = context.get("work")
        current_label = getattr(work, "title_fa", "جزئیات کتاب")
    elif view_name == "articles:list":
        current_label = "مقالات"
    elif view_name == "articles:detail":
        items.append({"label": "مقالات", "url": reverse("articles:list")})
        article = context.get("article")
        current_label = getattr(article, "title", "جزئیات مقاله")
    elif view_name == "cart:detail":
        current_label = "سبد خرید"
    elif view_name == "wishlist:detail":
        current_label = "قفسه علاقه‌مندی‌ها"
    elif view_name == "orders:checkout":
        items.append({"label": "سبد خرید", "url": reverse("cart:detail")})
        current_label = "نشانی و پرداخت"
    elif view_name == "orders:detail":
        items.append({"label": "حساب من", "url": reverse("accounts:profile")})
        order = context.get("order")
        current_label = getattr(order, "number", "جزئیات سفارش")
    elif view_name == "payments:sandbox":
        payment = context.get("payment")
        order = getattr(payment, "order", None)
        if order is not None:
            items.append(
                {
                    "label": "جزئیات سفارش",
                    "url": reverse("orders:detail", args=[order.number]),
                }
            )
        current_label = "درگاه پرداخت آزمایشی"

    if current_label:
        items.append({"label": current_label, "url": ""})

    return {"items": items if len(items) > 1 else []}
