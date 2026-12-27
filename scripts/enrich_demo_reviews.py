"""Keep the demo fixture populated with representative reader reviews."""

import json
from pathlib import Path


FIXTURE_PATH = Path(__file__).resolve().parents[1] / "catalog" / "fixtures" / "demo_data.json"
REVIEWERS = [
    (1001, "maryam.reader@elibook.local", "مریم", "نیک‌پی"),
    (1002, "ali.reader@elibook.local", "علی", "راد"),
    (1003, "sara.reader@elibook.local", "سارا", "مهرگان"),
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
RATING_GROUPS = [(5, 4, 4), (5, 5, 4), (4, 4, 3), (5, 4, 3)]


def user_fixture(pk, email, first_name, last_name):
    return {
        "model": "accounts.user",
        "pk": pk,
        "fields": {
            "password": "!",
            "last_login": None,
            "is_superuser": False,
            "first_name": first_name,
            "last_name": last_name,
            "is_staff": False,
            "is_active": True,
            "date_joined": "2026-11-20T10:00:00Z",
            "email": email,
            "phone": "",
            "birth_date": None,
            "avatar": "",
            "groups": [],
            "user_permissions": [],
        },
    }


def main():
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    sample_emails = {reviewer[1] for reviewer in REVIEWERS}
    data = [
        item
        for item in data
        if item["model"] != "reviews.review"
        and not (
            item["model"] == "accounts.user"
            and item["fields"].get("email") in sample_emails
        )
    ]
    works = [item for item in data if item["model"] == "catalog.work"]
    data.extend(user_fixture(*reviewer) for reviewer in REVIEWERS)

    review_pk = 10001
    for index, work in enumerate(works):
        comments = COMMENT_GROUPS[index % len(COMMENT_GROUPS)]
        ratings = RATING_GROUPS[index % len(RATING_GROUPS)]
        work["fields"]["rating"] = f"{sum(ratings) / len(ratings):.1f}"
        for reviewer, body, rating in zip(REVIEWERS, comments, ratings):
            data.append(
                {
                    "model": "reviews.review",
                    "pk": review_pk,
                    "fields": {
                        "work": work["pk"],
                        "user": reviewer[0],
                        "body": body.format(title=work["fields"]["title_fa"]),
                        "rating": rating,
                        "is_approved": True,
                        "created_at": "2026-11-20T10:00:00Z",
                    },
                }
            )
            review_pk += 1

    FIXTURE_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
