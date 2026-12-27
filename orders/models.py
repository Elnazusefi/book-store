import secrets
from django.conf import settings
from django.db import models

class Order(models.Model):
    STATUS_CHOICES = [("pending", "در انتظار پرداخت"), ("paid", "پرداخت‌شده"), ("processing", "در حال آماده‌سازی"), ("shipped", "ارسال‌شده"), ("delivered", "تحویل‌شده"), ("cancelled", "لغوشده")]
    number = models.CharField("شماره سفارش", max_length=20, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders", verbose_name="کاربر")
    status = models.CharField("وضعیت", max_length=20, choices=STATUS_CHOICES, default="pending")
    recipient_name = models.CharField("نام گیرنده", max_length=160)
    phone = models.CharField("شماره تماس", max_length=15)
    email = models.EmailField("ایمیل", blank=True)
    province = models.CharField("استان", max_length=80)
    city = models.CharField("شهر", max_length=80)
    postal_code = models.CharField("کد پستی", max_length=10)
    address = models.TextField("نشانی")
    shipping_method = models.CharField("روش ارسال", max_length=100, blank=True)
    tracking_code = models.CharField("کد رهگیری مرسوله", max_length=100, blank=True)
    tracking_url = models.URLField("لینک پیگیری مرسوله", blank=True)
    notes = models.TextField("توضیحات سفارش", blank=True)
    subtotal = models.DecimalField("جمع کالاها", max_digits=12, decimal_places=0)
    shipping_cost = models.DecimalField("هزینه ارسال", max_digits=12, decimal_places=0, default=0)
    total = models.DecimalField("مبلغ نهایی", max_digits=12, decimal_places=0)
    created_at = models.DateTimeField("تاریخ ثبت", auto_now_add=True)
    paid_at = models.DateTimeField("تاریخ پرداخت", null=True, blank=True)
    class Meta:
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"
    def save(self, *args, **kwargs):
        if not self.number:
            while True:
                candidate = "".join(secrets.choice("123456789") for _ in range(6))
                if not type(self).objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
        super().save(*args, **kwargs)
    def __str__(self): return self.number

    @property
    def is_paid(self):
        return self.paid_at is not None or self.status in ("paid", "processing", "shipped", "delivered")

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="سفارش")
    edition = models.ForeignKey("catalog.Edition", on_delete=models.PROTECT, verbose_name="نسخه کتاب")
    title = models.CharField("عنوان کتاب", max_length=220)
    publisher = models.CharField("ناشر", max_length=160)
    unit_price = models.DecimalField("قیمت واحد", max_digits=12, decimal_places=0)
    quantity = models.PositiveSmallIntegerField("تعداد")
    class Meta:
        verbose_name = "آیتم سفارش"
        verbose_name_plural = "آیتم‌های سفارش"
    @property
    def total(self): return self.unit_price * self.quantity

