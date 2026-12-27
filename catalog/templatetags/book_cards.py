from django import template


register = template.Library()


@register.filter
def jacket_index(work_id):
    """Pick a stable panel from book-jackets.svg across editions and sort orders."""
    return work_id % 8
