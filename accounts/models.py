from django.contrib.auth.hashers import check_password
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone

class UserManager(BaseUserManager):
    use_in_migrations = True
    def create_user(self, phone=None, password=None, email=None, **extra):
        phone = phone.strip() if phone else None
        email = self.normalize_email(email) if email else None
        if not phone and not email:
            raise ValueError("شماره موبایل یا ایمیل الزامی است.")
        user = self.model(phone=phone, email=email, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone=None, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        if not extra.get("is_staff") or not extra.get("is_superuser"):
            raise ValueError("کاربر مدیر باید دسترسی کامل داشته باشد.")
        return self.create_user(phone=phone, password=password, **extra)

class User(AbstractUser):
    username = None
    email = models.EmailField("ایمیل", unique=True, null=True, blank=True)
    first_name = models.CharField("نام", max_length=100, blank=True)
    last_name = models.CharField("نام خانوادگی", max_length=100, blank=True)
    phone = models.CharField("شماره موبایل", max_length=11, unique=True, null=True, blank=True)
    birth_date = models.DateField("تاریخ تولد", null=True, blank=True)
    avatar = models.ImageField("تصویر پروفایل", upload_to="avatars/", blank=True)
    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []
    objects = UserManager()
    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"
    def __str__(self): return self.get_full_name() or self.phone or self.email or f"کاربر {self.pk}"


class OTPChallenge(models.Model):
    phone = models.CharField("شماره موبایل", max_length=11, db_index=True)
    code_hash = models.CharField("هش کد", max_length=128)
    expires_at = models.DateTimeField("زمان انقضا")
    attempts = models.PositiveSmallIntegerField("تعداد تلاش", default=0)
    consumed_at = models.DateTimeField("زمان مصرف", null=True, blank=True)
    request_ip = models.GenericIPAddressField("آی‌پی درخواست‌کننده", null=True, blank=True)
    provider_message_id = models.CharField("شناسه پیام سرویس‌دهنده", max_length=64, null=True, blank=True)
    created_at = models.DateTimeField("زمان ایجاد", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "کد ورود"
        verbose_name_plural = "کدهای ورود"
        ordering = ("-created_at",)

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    def matches(self, code):
        return check_password(code, self.code_hash)

class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses", verbose_name="کاربر")
    title = models.CharField("عنوان", max_length=80, default="خانه")
    recipient_name = models.CharField("نام گیرنده", max_length=160)
    phone = models.CharField("شماره تماس", max_length=15)
    province = models.CharField("استان", max_length=80)
    city = models.CharField("شهر", max_length=80)
    postal_code = models.CharField("کد پستی", max_length=10)
    address = models.TextField("نشانی")
    is_default = models.BooleanField("پیش‌فرض", default=False)
    class Meta:
        verbose_name = "نشانی"
        verbose_name_plural = "نشانی‌ها"
    def __str__(self): return f"{self.title} - {self.user}"

