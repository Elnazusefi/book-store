import secrets

from django.db import migrations


def replace_order_numbers(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    used_numbers = set(Order.objects.values_list("number", flat=True))

    for order in Order.objects.order_by("pk").iterator():
        used_numbers.discard(order.number)
        while True:
            candidate = "".join(secrets.choice("123456789") for _ in range(6))
            if candidate not in used_numbers:
                break
        Order.objects.filter(pk=order.pk).update(number=candidate)
        used_numbers.add(candidate)


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0003_order_email_order_notes"),
    ]

    operations = [
        migrations.RunPython(replace_order_numbers, migrations.RunPython.noop),
    ]
