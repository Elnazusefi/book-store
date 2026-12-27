from django.db import models
from django.urls import reverse
from django.conf import settings

class Article(models.Model):
    title = models.CharField("عنوان", max_length=220)
    slug = models.SlugField("نامک", unique=True, allow_unicode=True)
    excerpt = models.TextField("خلاصه", max_length=400)
    body = models.TextField("متن")
    image = models.ImageField("تصویر", upload_to="articles/", blank=True)
    image_url = models.URLField("تصویر خارجی", blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="نویسنده")
    is_published = models.BooleanField("منتشر شده", default=True)
    is_featured = models.BooleanField("ویژه", default=False)
    published_at = models.DateTimeField("تاریخ انتشار")
    class Meta: ordering = ["-published_at"]; verbose_name = "مقاله"; verbose_name_plural = "مقالات"
    def __str__(self): return self.title
    def get_absolute_url(self): return reverse("articles:detail", args=[self.slug])
    @property
    def image_src(self): return self.image.url if self.image else self.image_url

