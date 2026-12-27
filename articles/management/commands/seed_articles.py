from django.core.management.base import BaseCommand

from articles.seed_data import ARTICLES, seed_articles


class Command(BaseCommand):
    help = "ایجاد یا به‌روزرسانی مقاله‌های واقعی نمونه با تصاویر محلی"

    def handle(self, *args, **options):
        seed_articles()
        self.stdout.write(
            self.style.SUCCESS(f"{len(ARTICLES)} مقاله با موفقیت ایجاد یا به‌روزرسانی شد.")
        )
