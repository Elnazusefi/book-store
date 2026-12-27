from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from catalog.models import Edition
from .models import WishlistItem
@login_required
def detail(request): return render(request, "wishlist/detail.html", {"items": request.user.wishlist_items.select_related("edition", "edition__work", "edition__work__author", "edition__publisher")})
@login_required
def toggle(request, edition_id):
    if request.method == "POST":
        edition = get_object_or_404(Edition.objects.select_related("work"), pk=edition_id); item = WishlistItem.objects.filter(user=request.user, edition=edition).first()
        if item:
            item.delete()
            is_wishlisted = False
            message = "کتاب با موفقیت از قفسه شما حذف شد"
        else:
            WishlistItem.objects.create(user=request.user, edition=edition)
            is_wishlisted = True
            message = "کتاب با موفقیت به قفسه شما اضافه شد"
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"is_wishlisted": is_wishlisted, "message": message})
        messages.success(request, message)
    return redirect(request.POST.get("next") or "wishlist:detail")

