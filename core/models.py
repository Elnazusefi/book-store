from django.db import models

class NewsletterSubscription(models.Model):
    email = models.EmailField("ایمیل", unique=True)
    is_active = models.BooleanField("فعال", default=True)
    created_at = models.DateTimeField("تاریخ عضویت", auto_now_add=True)

    class Meta:
        verbose_name = "عضویت خبرنامه"
        verbose_name_plural = "عضویت‌های خبرنامه"

    def __str__(self): return self.email

class ContactMessage(models.Model):
    name = models.CharField("نام", max_length=160)
    email = models.EmailField("ایمیل")
    phone = models.CharField("شماره تماس", max_length=15, blank=True)
    subject = models.CharField("موضوع", max_length=200)
    message = models.TextField("پیام")
    is_read = models.BooleanField("خوانده شده", default=False)
    created_at = models.DateTimeField("تاریخ ارسال", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "پیام تماس"
        verbose_name_plural = "پیام‌های تماس"

    def __str__(self): return self.subject
