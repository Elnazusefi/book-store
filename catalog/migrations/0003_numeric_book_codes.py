import re

from django.core.validators import RegexValidator
from django.db import migrations, models


BOOK_CODE_PATTERN = re.compile(r"^[0-9]{4,5}$")


def normalize_book_codes(apps, schema_editor):
    Edition = apps.get_model("catalog", "Edition")
    editions = list(Edition.objects.order_by("id"))
    used_codes = {
        edition.book_code
        for edition in editions
        if BOOK_CODE_PATTERN.fullmatch(edition.book_code or "")
    }
    next_code = 1000

    for edition in editions:
        if BOOK_CODE_PATTERN.fullmatch(edition.book_code or ""):
            continue
        while str(next_code) in used_codes:
            next_code += 1
        edition.book_code = str(next_code)
        edition.save(update_fields=["book_code"])
        used_codes.add(edition.book_code)
        next_code += 1


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0002_alter_author_options_alter_category_options_and_more"),
    ]

    operations = [
        migrations.RunPython(normalize_book_codes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="edition",
            name="book_code",
            field=models.CharField(
                max_length=5,
                unique=True,
                validators=[
                    RegexValidator(
                        regex="^[0-9]{4,5}$",
                        message="کد کتاب باید فقط شامل ۴ یا ۵ رقم باشد.",
                    )
                ],
                verbose_name="کد کتاب",
            ),
        ),
    ]
