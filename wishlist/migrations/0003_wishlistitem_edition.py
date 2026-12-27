import django.db.models.deletion
from django.db import migrations, models


def move_wishlist_to_editions(apps, schema_editor):
    WishlistItem = apps.get_model("wishlist", "WishlistItem")
    Edition = apps.get_model("catalog", "Edition")
    for item in WishlistItem.objects.all().iterator():
        edition = (
            Edition.objects.filter(work_id=item.work_id, is_active=True)
            .order_by("-stock", "sale_price", "price", "id")
            .first()
            or Edition.objects.filter(work_id=item.work_id).order_by("id").first()
        )
        if edition is None:
            item.delete()
            continue
        item.edition_id = edition.id
        item.save(update_fields=["edition"])


def move_wishlist_to_works(apps, schema_editor):
    WishlistItem = apps.get_model("wishlist", "WishlistItem")
    for item in WishlistItem.objects.select_related("edition").all().iterator():
        item.work_id = item.edition.work_id
        item.save(update_fields=["work"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0003_numeric_book_codes"),
        ("wishlist", "0002_alter_wishlistitem_options_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="wishlistitem",
            name="work",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="wishlisted_by", to="catalog.work", verbose_name="کتاب"),
        ),
        migrations.AddField(
            model_name="wishlistitem",
            name="edition",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="wishlisted_by", to="catalog.edition", verbose_name="نسخه کتاب"),
        ),
        migrations.RunPython(move_wishlist_to_editions, move_wishlist_to_works),
        migrations.RemoveConstraint(
            model_name="wishlistitem",
            name="unique_user_work_wishlist",
        ),
        migrations.RemoveField(
            model_name="wishlistitem",
            name="work",
        ),
        migrations.AlterField(
            model_name="wishlistitem",
            name="edition",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="wishlisted_by", to="catalog.edition", verbose_name="نسخه کتاب"),
        ),
        migrations.AddConstraint(
            model_name="wishlistitem",
            constraint=models.UniqueConstraint(fields=("user", "edition"), name="unique_user_edition_wishlist"),
        ),
    ]
