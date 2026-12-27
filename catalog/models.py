from decimal import Decimal
from django.core.validators import RegexValidator
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین به‌روزرسانی", auto_now=True)
    class Meta: abstract = True

class Category(models.Model):
    name = models.CharField("نام", max_length=100)
    slug = models.SlugField("نامک", unique=True, allow_unicode=True)
    description = models.TextField("توضیح", blank=True)
    icon = models.CharField("نام آیکون", max_length=40, default="book-open")
    order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)
    class Meta: ordering = ["order", "name"]; verbose_name = "دسته‌بندی"; verbose_name_plural = "دسته‌بندی‌ها"
    def __str__(self): return self.name
    def get_absolute_url(self): return reverse("catalog:list") + f"?category={self.slug}"

class Author(models.Model):
    name = models.CharField("نام", max_length=160)
    slug = models.SlugField("نامک", unique=True, allow_unicode=True)
    bio = models.TextField("زندگی‌نامه", blank=True)
    class Meta:
        verbose_name = "نویسنده"
        verbose_name_plural = "نویسندگان"
    def __str__(self): return self.name

class Translator(models.Model):
    name = models.CharField("نام", max_length=160)
    slug = models.SlugField("نامک", unique=True, allow_unicode=True)
    class Meta:
        verbose_name = "مترجم"
        verbose_name_plural = "مترجمان"
    def __str__(self): return self.name

class Publisher(models.Model):
    name = models.CharField("نام", max_length=160)
    slug = models.SlugField("نامک", unique=True, allow_unicode=True)
    logo_url = models.URLField("نشانی لوگو", blank=True)
    description = models.TextField("درباره ناشر", blank=True)
    class Meta:
        verbose_name = "ناشر"
        verbose_name_plural = "ناشران"
    def __str__(self): return self.name
    def get_absolute_url(self): return reverse("catalog:publisher", args=[self.slug])

class Work(TimeStampedModel):
    title_fa = models.CharField("عنوان فارسی", max_length=220)
    title_en = models.CharField("عنوان انگلیسی", max_length=220, blank=True)
    slug = models.SlugField("نامک", unique=True, allow_unicode=True)
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name="works", verbose_name="نویسنده")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="works", verbose_name="دسته‌بندی")
    description = models.TextField("معرفی کتاب")
    summary = models.CharField("خلاصه کوتاه کتاب", max_length=240, blank=True)
    rating = models.DecimalField("امتیاز", max_digits=2, decimal_places=1, default=0, validators=[MinValueValidator(0), MaxValueValidator(5)])
    is_featured = models.BooleanField("ویژه", default=False)
    class Meta: ordering = ["-created_at"]; verbose_name = "کتاب"; verbose_name_plural = "کتاب‌ها"
    def __str__(self): return self.title_fa
    def get_absolute_url(self): return reverse("catalog:detail", args=[self.slug])
    @property
    def primary_edition(self):
        return self.editions.filter(is_active=True).order_by("-stock", "sale_price", "price").first()

class Edition(TimeStampedModel):
    COVER_CHOICES = [("paperback", "شومیز"), ("hardcover", "گالینگور"), ("leather", "چرمی")]
    book_code = models.CharField(
        "کد کتاب",
        max_length=5,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[0-9]{4,5}$",
                message="کد کتاب باید فقط شامل ۴ یا ۵ رقم باشد.",
            )
        ],
    )
    work = models.ForeignKey(Work, on_delete=models.CASCADE, related_name="editions", verbose_name="کتاب")
    isbn = models.CharField("شابک", max_length=20, unique=True)
    size = models.CharField("قطع", max_length=40, default="رقعی")
    pages = models.PositiveIntegerField("تعداد صفحه")
    publish_year_sh = models.PositiveSmallIntegerField("سال انتشار شمسی")
    publish_year_ad = models.PositiveSmallIntegerField("سال انتشار میلادی")
    cover_type = models.CharField("نوع جلد", max_length=20, choices=COVER_CHOICES, default="paperback")
    print_series = models.PositiveSmallIntegerField("سری چاپ", default=1)
    translators = models.ManyToManyField(Translator, related_name="editions", blank=True, verbose_name="مترجمان")
    publisher = models.ForeignKey(Publisher, on_delete=models.PROTECT, related_name="editions", verbose_name="ناشر")
    cover = models.ImageField("تصویر جلد", upload_to="books/%Y/%m/", blank=True)
    cover_url = models.URLField("تصویر جلد خارجی", blank=True)
    price = models.DecimalField("قیمت", max_digits=12, decimal_places=0)
    sale_price = models.DecimalField("قیمت با تخفیف", max_digits=12, decimal_places=0, null=True, blank=True)
    stock = models.PositiveIntegerField("موجودی", default=0)
    sold_count = models.PositiveIntegerField("تعداد فروش", default=0)
    is_active = models.BooleanField("فعال", default=True)
    source_url = models.URLField("منبع متادیتا", blank=True)
    class Meta: ordering = ["sale_price", "price"]; verbose_name = "نسخه کتاب"; verbose_name_plural = "نسخه‌های کتاب"
    def __str__(self): return f"{self.work} - {self.publisher}"
    def save(self, *args, **kwargs):
        if self.stock == 0 and self.sale_price is not None:
            self.sale_price = None
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"sale_price"}
        return super().save(*args, **kwargs)
    @property
    def current_price(self): return self.sale_price if self.is_available and self.sale_price is not None else self.price
    @property
    def discount_percent(self):
        if not self.is_available or self.sale_price is None or not self.price: return 0
        return int((Decimal(1) - self.sale_price / self.price) * 100)
    @property
    def cover_src(self): return self.cover.url if self.cover else self.cover_url
    @property
    def is_available(self): return self.is_active and self.stock > 0

