# Elibook

فروشگاه آنلاین فارسی و راست‌چین کتاب با Django، PostgreSQL و Tailwind CSS. معماری کاتالوگ بر پایه «اثر اصلی + نسخه چاپی» است؛ بنابراین ترجمه‌ها و ناشران مختلف یک عنوان در صفحه مشترک مقایسه می‌شوند.

## امکانات

- Custom User مبتنی بر ایمیل، پروفایل و نشانی‌ها
- کاتالوگ، جست‌وجو و فیلتر بر اساس دسته، ناشر، تازگی، فروش و محبوبیت
- چند نسخه برای هر عنوان، موجودی مستقل، تخفیف و وضعیت ناموجود
- سبد خرید مهمان/کاربر، علاقه‌مندی، دیدگاه کاربران و خبرنامه
- ثبت سفارش اتمیک و درگاه قابل‌تعویض؛ Sandbox داخلی و اتصال زرین‌پال Sandbox
- پنل مدیریت Django برای همه موجودیت‌ها
- رابط RTL واکنش‌گرا با Tailwind، فونت وزیر محلی، Swiper و SweetAlert2
- fixture شامل ۶۰ عنوان نمونه، ۶۳ نسخه و ۳ مقاله

## اجرای محلی

```powershell
Copy-Item .env.example .env
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata demo_data
npm install
npm run build
python manage.py createsuperuser
python manage.py runserver
```

حالت توسعه فعلاً با `USE_SQLITE=1` در `.env` از SQLite استفاده می‌کند و به سرویس جداگانه‌ای نیاز ندارد. تنظیمات PostgreSQL برای فعال‌سازی آینده در همان فایل باقی مانده است؛ برای تغییر دیتابیس کافی است `USE_SQLITE=0` شود و مشخصات اتصال PostgreSQL تنظیم شوند. این پروژه از Docker استفاده نمی‌کند.

## پرداخت

حالت پیش‌فرض `PAYMENT_GATEWAY=sandbox` است و هیچ تراکنش واقعی انجام نمی‌دهد. برای زرین‌پال Sandbox، `PAYMENT_GATEWAY=zarinpal` و `ZARINPAL_MERCHANT_ID` را تنظیم کنید.

## تست

```powershell
$env:USE_SQLITE='1'
python manage.py test
```

SQLite فقط برای تست سریع محلی است؛ اجرای اصلی پروژه PostgreSQL است. فایل `catalog/fixtures/demo_data.json` داده نمایشی دارد: توضیح‌ها تألیفی‌اند و همه جلدهای کتاب از صفحات متناظر در ایران‌کتاب و CDN رسمی تصاویر آن بارگذاری می‌شوند. فایل `catalog/fixtures/iranketab_covers.json` صفحه منبع هر عنوان را نگه می‌دارد و اسکریپت `scripts/fetch_iranketab_covers.py` فرایند تطبیق را قابل تکرار می‌کند. پیش از استفاده تجاری، شابک، قیمت، ناشر و مجوز استفاده از تصاویر را با منبع رسمی راستی‌آزمایی کنید.
