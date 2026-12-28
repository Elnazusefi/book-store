# Elibook

فروشگاه آنلاین فارسی و راست‌چین کتاب با Django، MySQL و Tailwind CSS. معماری کاتالوگ بر پایه «اثر اصلی + نسخه چاپی» است؛ بنابراین ترجمه‌ها و ناشران مختلف یک عنوان در صفحه مشترک مقایسه می‌شوند.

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

برای نصب تازه، در MySQL 8 یک پایگاه داده با کدگذاری `utf8mb4` بسازید و به کاربر پروژه دسترسی بدهید.

```sql
CREATE DATABASE elibook CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
```

اگر فایل `.env` ندارید، از روی `.env.example` یک نسخه بسازید. برای اتصال به MySQL مقدار `DB_ENGINE=mysql` را انتخاب کنید و `MYSQL_DATABASE`، `MYSQL_USER`، `MYSQL_PASSWORD`، `MYSQL_HOST` و `MYSQL_PORT` را در `.env` تنظیم کنید.

دستورهای زیر برای نصب تازه با داده‌های نمونه هستند. روی پایگاه داده‌ای که اطلاعات فروشگاه را دارد، `loaddata demo_data` را اجرا نکنید.

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata demo_data
npm install
npm run build
python manage.py createsuperuser
python manage.py runserver
```

برای انتخاب SQLite یا PostgreSQL مقدار `DB_ENGINE` را به `sqlite` یا `postgresql` تغییر دهید و سرور را دوباره اجرا کنید. اگر این متغیر تنظیم نشده باشد، تنظیم قبلی `USE_SQLITE` اعمال می‌شود. تغییر موتور پایگاه داده یا اجرای `migrate` داده‌ها را بین دو پایگاه منتقل نمی‌کند. پیش از تغییر اتصال، نسخهٔ پشتیبان بگیرید، داده‌ها را منتقل و تطبیق دهید و مطمئن شوید نوشتن روی پایگاه قبلی متوقف شده است.

## پرداخت

حالت پیش‌فرض `PAYMENT_GATEWAY=sandbox` است و هیچ تراکنش واقعی انجام نمی‌دهد. برای زرین‌پال Sandbox، `PAYMENT_GATEWAY=zarinpal` و `ZARINPAL_MERCHANT_ID` را تنظیم کنید.

## تست

```powershell
.\.venv\Scripts\python.exe manage.py test
```

برای تست روی MySQL، کاربر باید بتواند پایگاه دادهٔ آزمایشی را بسازد و حذف کند. برای تست سریع با SQLite می‌توانید پیش از دستور تست `$env:DB_ENGINE='sqlite'` را در PowerShell تنظیم و پس از آن با `Remove-Item Env:DB_ENGINE` پاک کنید.

فایل `catalog/fixtures/demo_data.json` داده نمایشی دارد. توضیح‌ها تألیفی‌اند و همه جلدهای کتاب از صفحات متناظر در ایران‌کتاب و CDN رسمی تصاویر آن بارگذاری می‌شوند. فایل `catalog/fixtures/iranketab_covers.json` صفحه منبع هر عنوان را نگه می‌دارد و اسکریپت `scripts/fetch_iranketab_covers.py` فرایند تطبیق را قابل تکرار می‌کند. پیش از استفاده تجاری، شابک، قیمت، ناشر و مجوز استفاده از تصاویر را با منبع رسمی راستی‌آزمایی کنید.
