from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

class Review(models.Model):
    work = models.ForeignKey("catalog.Work", on_delete=models.CASCADE, related_name="reviews", verbose_name="کتاب")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews", verbose_name="کاربر")
    body = models.TextField("نظر", max_length=1200)
    rating = models.PositiveSmallIntegerField("امتیاز", validators=[MinValueValidator(1), MaxValueValidator(5)])
    is_approved = models.BooleanField("تأیید شده", default=True)
    created_at = models.DateTimeField("تاریخ ثبت", auto_now_add=True)
    class Meta: ordering = ["-created_at"]; constraints = [models.UniqueConstraint(fields=["work", "user"], name="one_review_per_user_work")]; verbose_name = "دیدگاه"; verbose_name_plural = "دیدگاه‌ها"
    def __str__(self): return f"{self.user} - {self.work}"

