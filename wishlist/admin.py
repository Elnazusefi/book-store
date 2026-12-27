from django.contrib import admin
from .models import WishlistItem


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("edition", "user", "created_at")
    list_select_related = ("user", "edition", "edition__work", "edition__publisher")
    search_fields = ("edition__work__title_fa", "user__email", "user__first_name", "user__last_name")
    ordering = ("-created_at",)
