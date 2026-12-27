from decimal import Decimal, ROUND_HALF_UP

from django.db import migrations
from django.db.models import Avg


REVIEWERS = [
    ("maryam.reader@elibook.local", "مریم", "نیک‌پی"),
    ("ali.reader@elibook.local", "علی", "راد"),
    ("sara.reader@elibook.local", "سارا", "مهرگان"),
]

COMMENT_GROUPS = [
    (
        "نثر روان و ایده‌های کتاب برایم جذاب بود. «{title}» از آن کتاب‌هایی است که بعد از تمام شدن هم ذهن را درگیر نگه می‌دارد.",
        "چاپ تمیز و خوانایی خوبی داشت. روایت کتاب منسجم است و برای آشنایی با موضوع، نقطه شروع قابل اعتمادی به نظر می‌رسد.",
        "بعضی بخش‌ها می‌توانست کوتاه‌تر باشد، اما در مجموع از خواندنش لذت بردم و نکته‌های زیادی برای یادداشت کردن داشت.",
    ),
    (
        "«{title}» را با انتظار زیادی شروع کردم و خوشبختانه ناامید نشدم. لحن اثر صمیمی است و ریتم خوبی دارد.",
        "کتابی خوش‌خوان و فکرشده است. ترجمه روان بود و مفاهیم بدون پیچیدگی اضافه منتقل شده‌اند.",
        "شروع کتاب کمی آرام است، ولی هرچه جلوتر می‌رود جذاب‌تر می‌شود. برای خواندن دوباره هم انتخابش می‌کنم.",
    ),
    (
        "بیشتر از همه، نگاه متفاوت نویسنده در «{title}» را دوست داشتم. کتاب فرصت خوبی برای مکث و دوباره فکر کردن می‌دهد.",
        "کیفیت محتوا خوب است و فصل‌بندی کمک می‌کند کتاب را با تمرکز بیشتری دنبال کنید. تجربه خواندن رضایت‌بخشی بود.",
        "همه بخش‌ها به یک اندازه قوی نیستند، بااین‌حال ایده اصلی ارزش خواندن دارد و گفت‌وگوهای خوبی ایجاد می‌کند.",
    ),
    (
        "از آن کتاب‌هایی بود که خیلی زود با فضای آن ارتباط گرفتم. «{title}» هم سرگرم‌کننده است و هم حرفی برای گفتن دارد.",
        "انتخاب واژه‌ها و ریتم متن را دوست داشتم. نسخه‌ای که خواندم کیفیت مناسبی داشت و چشم را خسته نمی‌کرد.",
        "کتاب خوب و قابل پیشنهادی است؛ فقط در میانه کمی افت ریتم دارد. پایان‌بندی دوباره جذابیت را برمی‌گرداند.",
    ),
]

RATING_GROUPS = [
    (5, 4, 4),
    (5, 5, 4),
    (4, 4, 3),
    (5, 4, 3),
]


def seed_reviews(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    Work = apps.get_model("catalog", "Work")
    Review = apps.get_model("reviews", "Review")

    if not Work.objects.exists():
        return

    reviewers = []
    for email, first_name, last_name in REVIEWERS:
        user, _ = User.objects.get_or_create(
            email=email,
            defaults={
                "first_name": first_name,
                "last_name": last_name,
                "password": "!",
                "is_active": True,
            },
        )
        reviewers.append(user)

    for index, work in enumerate(Work.objects.order_by("id")):
        comments = COMMENT_GROUPS[index % len(COMMENT_GROUPS)]
        ratings = RATING_GROUPS[index % len(RATING_GROUPS)]
        for reviewer, body, rating in zip(reviewers, comments, ratings):
            Review.objects.update_or_create(
                work_id=work.id,
                user_id=reviewer.id,
                defaults={
                    "body": body.format(title=work.title_fa),
                    "rating": rating,
                    "is_approved": True,
                },
            )

        average = Review.objects.filter(
            work_id=work.id, is_approved=True
        ).aggregate(value=Avg("rating"))["value"]
        work.rating = Decimal(str(average or 0)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
        work.save(update_fields=["rating"])


def remove_seeded_reviews(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(email__in=[reviewer[0] for reviewer in REVIEWERS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_alter_address_options_alter_user_options_and_more"),
        ("catalog", "0003_numeric_book_codes"),
        ("reviews", "0002_alter_review_options_alter_review_created_at_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_reviews, remove_seeded_reviews),
    ]
