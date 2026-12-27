from decimal import Decimal, ROUND_HALF_UP

from django.db.models import Avg
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from catalog.models import Work

from .models import Review


def update_work_rating(work_id):
    average = (
        Review.objects.filter(work_id=work_id, is_approved=True)
        .aggregate(value=Avg("rating"))["value"]
    )
    rating = Decimal(str(average or 0)).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_UP
    )
    Work.objects.filter(pk=work_id).update(rating=rating)


@receiver(post_save, sender=Review)
@receiver(post_delete, sender=Review)
def sync_work_rating(sender, instance, **kwargs):
    if kwargs.get("raw"):
        return
    update_work_rating(instance.work_id)
