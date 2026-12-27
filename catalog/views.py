from django.core.paginator import Paginator
from django.db.models import F, Q, Window
from django.db.models.functions import RowNumber
from django.shortcuts import get_object_or_404, render
from .models import Category, Edition, Publisher, Work
from .publisher_logos import featured_publisher_logo

EDITION_SORTS = {
    "newest": ("-created_at", "-id"),
    "bestselling": ("-sold_count", "-created_at", "-id"),
    "popular": ("-work__rating", "-created_at", "-id"),
    "price_low": ("price", "id"),
}

def _edition_ordering(sort):
    return EDITION_SORTS.get(sort, EDITION_SORTS["newest"])

def _one_edition_per_work(queryset, ordering):
    rank_order = [
        F(field.removeprefix("-")).desc() if field.startswith("-") else F(field).asc()
        for field in ordering
    ]
    return (
        queryset.annotate(
            work_rank=Window(
                expression=RowNumber(),
                partition_by=[F("work_id")],
                order_by=rank_order,
            )
        )
        .filter(work_rank=1)
        .order_by(*ordering)
    )

def _filtered_editions(request, queryset):
    q = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "newest")
    category = request.GET.get("category")
    if category:
        queryset = queryset.filter(work__category__slug=category)
    if q:
        queryset = queryset.filter(
            Q(work__title_fa__icontains=q)
            | Q(work__title_en__icontains=q)
            | Q(work__author__name__icontains=q)
            | Q(publisher__name__icontains=q)
        )
    return queryset.order_by(*_edition_ordering(sort)), q, sort

def book_list(request):
    qs, q, sort = _filtered_editions(request, Edition.objects.select_related("work", "work__author", "publisher").filter(is_active=True, stock__gt=0))
    qs = _one_edition_per_work(qs, _edition_ordering(sort))
    return render(request, "catalog/list.html", {"page_obj": Paginator(qs, 12).get_page(request.GET.get("page")), "categories": Category.objects.all(), "query": q, "sort": sort})

def book_detail(request, slug):
    work = get_object_or_404(Work.objects.select_related("author", "category"), slug=slug)
    editions = list(
        work.editions.select_related("publisher")
        .prefetch_related("translators")
        .filter(is_active=True)
    )
    primary_edition = next(
        (edition for edition in editions if edition.is_available),
        None,
    )
    if primary_edition:
        editions = (
            [primary_edition]
            + [edition for edition in editions if edition.id != primary_edition.id and edition.is_available]
            + [edition for edition in editions if edition.id != primary_edition.id and not edition.is_available]
        )
    else:
        editions = [edition for edition in editions if not edition.is_available]
    reviews = list(work.reviews.select_related("user").filter(is_approved=True))
    wishlisted_edition_ids = set()
    if request.user.is_authenticated:
        wishlisted_edition_ids = set(
            request.user.wishlist_items.filter(edition__work=work)
            .values_list("edition_id", flat=True)
        )
    for edition in editions:
        edition.is_wishlisted = edition.id in wishlisted_edition_ids
    return render(
        request,
        "catalog/detail.html",
        {
            "work": work,
            "editions": editions,
            "primary_edition": primary_edition,
            "reviews": reviews,
        },
    )

def publisher_detail(request, slug):
    publisher = get_object_or_404(Publisher, slug=slug)
    publisher.featured_logo = featured_publisher_logo(publisher)
    qs, q, sort = _filtered_editions(request, publisher.editions.select_related("work", "work__author").filter(is_active=True))
    return render(request, "catalog/publisher.html", {"publisher": publisher, "page_obj": Paginator(qs, 12).get_page(request.GET.get("page")), "query": q, "sort": sort})

