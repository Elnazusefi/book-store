from django.db import models

class Payment(models.Model):
    STATUS_CHOICES = [("initiated", "ایجادشده"), ("verified", "تأییدشده"), ("failed", "ناموفق")]
    order = models.ForeignKey("orders.Order", on_delete=models.PROTECT, related_name="payments", verbose_name="سفارش")
    authority = models.CharField("شناسه درگاه", max_length=100, unique=True)
    ref_id = models.CharField("شماره پیگیری", max_length=100, blank=True)
    amount = models.DecimalField("مبلغ", max_digits=12, decimal_places=0)
    status = models.CharField("وضعیت", max_length=20, choices=STATUS_CHOICES, default="initiated")
    raw_response = models.JSONField("پاسخ خام درگاه", default=dict, blank=True)
    created_at = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)
    verified_at = models.DateTimeField("تاریخ تأیید", null=True, blank=True)
    class Meta:
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت‌ها"

    @property
    def method_label(self):
        if isinstance(self.raw_response, dict):
            if self.raw_response.get("sandbox") == "local":
                return "درگاه آزمایشی"
            if isinstance(self.raw_response.get("data"), dict):
                return "درگاه زرین‌پال"
        return "روش پرداخت"

    @property
    def card_last_four(self):
        data = self.raw_response.get("data") if isinstance(self.raw_response, dict) else None
        card = data.get("card_pan") if isinstance(data, dict) else None
        if isinstance(card, str) and len(card) >= 4 and card[-4:].isdigit():
            return card[-4:]
        return ""

