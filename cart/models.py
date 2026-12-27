from django.conf import settings
from django.db import models

class Cart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart", null=True, blank=True, verbose_name="کاربر")
    session_key = models.CharField("شناسه نشست", max_length=40, blank=True, db_index=True)
    updated_at = models.DateTimeField("آخرین به‌روزرسانی", auto_now=True)
    class Meta:
        verbose_name = "سبد خرید"
        verbose_name_plural = "سبدهای خرید"
    def __str__(self): return f"سبد {self.user or self.session_key}"
    @property
    def total(self): return sum(item.total for item in self.items.select_related("edition"))
    @property
    def count(self): return sum(item.quantity for item in self.items.all())

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items", verbose_name="سبد خرید")
    edition = models.ForeignKey("catalog.Edition", on_delete=models.CASCADE, related_name="cart_items", verbose_name="نسخه کتاب")
    quantity = models.PositiveSmallIntegerField("تعداد", default=1)
    class Meta: constraints = [models.UniqueConstraint(fields=["cart", "edition"], name="unique_cart_edition")]; verbose_name = "آیتم سبد خرید"; verbose_name_plural = "آیتم‌های سبد خرید"
    @property
    def total(self): return self.edition.current_price * self.quantity

