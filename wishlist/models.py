from django.conf import settings
from django.db import models

class WishlistItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items", verbose_name="کاربر")
    edition = models.ForeignKey("catalog.Edition", on_delete=models.CASCADE, related_name="wishlisted_by", verbose_name="نسخه کتاب")
    created_at = models.DateTimeField("تاریخ افزودن", auto_now_add=True)
    class Meta: ordering = ["-created_at"]; constraints = [models.UniqueConstraint(fields=["user", "edition"], name="unique_user_edition_wishlist")]; verbose_name = "علاقه‌مندی"; verbose_name_plural = "علاقه‌مندی‌ها"

    def __str__(self):
        return f"{self.edition.work.title_fa} — {self.user}"

