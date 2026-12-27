from django.contrib import messages
from django.db.models import Case, Count, F, Q, When, Window
from django.db.models.functions import RowNumber
from django.shortcuts import redirect, render
from articles.models import Article
from catalog.models import Category, Edition, Publisher
from catalog.publisher_logos import featured_publisher_logo
from .forms import ContactForm, NewsletterForm

def _one_edition_per_work(editions, *ordering, limit=4):
    rank_order = [
        F(field.removeprefix("-")).desc() if field.startswith("-") else F(field).asc()
        for field in ordering
    ]
    return (
        editions.select_related("work", "work__author", "publisher")
        .annotate(
            work_rank=Window(
                expression=RowNumber(),
                partition_by=[F("work_id")],
                order_by=rank_order,
            )
        )
        .filter(work_rank=1)
        .order_by(*ordering)[:limit]
    )

def home(request):
    publishers = list(
        Publisher.objects.annotate(
            title_count=Count("editions__work", filter=Q(editions__is_active=True), distinct=True),
        ).order_by("pk")[:8]
    )
    for publisher in publishers:
        publisher.featured_logo = featured_publisher_logo(publisher)

    available = Edition.objects.filter(is_active=True, stock__gt=0)
    newest = list(_one_edition_per_work(available, "-created_at", "-id"))
    bestsellers = list(_one_edition_per_work(available, "-sold_count", "-created_at", "-id"))
    remaining = available.exclude(work_id__in={item.work_id for item in newest + bestsellers})
    # Prefer uploaded covers over third-party images for the first screen.
    spotlight = list(_one_edition_per_work(
        remaining.select_related("work__category").annotate(
            cover_priority=Case(When(cover="", then=1), default=0),
        ),
        "cover_priority", "-work__is_featured", "-work__rating", "-sold_count", "-id", limit=3,
    ))
    published = Article.objects.filter(is_published=True)
    classics_slug = "reading-classics"
    return render(request, "core/home.html", {
        "categories": Category.objects.all()[:8],
        "spotlight": spotlight or newest[:3],
        "new_editions": newest,
        "best_editions": bestsellers,
        "recommended_editions": _one_edition_per_work(
            remaining.filter(work__is_featured=True).exclude(work_id__in=[item.work_id for item in spotlight]),
            "-work__rating", "-sold_count", "-id",
        ),
        "publishers": publishers,
        "featured_article": published.filter(is_featured=True).exclude(slug=classics_slug).first(),
        "classic_article": published.filter(slug=classics_slug).first(),
    })
def about(request): return render(request, "core/about.html")
def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid(): form.save(); messages.success(request, "پیام شما دریافت شد؛ به‌زودی پاسخ می‌دهیم."); return redirect("core:contact")
    return render(request, "core/contact.html", {"form": form})
def newsletter(request):
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        if form.is_valid(): form.save(); messages.success(request, "عضویت شما در خبرنامه ثبت شد.")
        else: messages.info(request, "این ایمیل قبلاً در خبرنامه ثبت شده است.")
    return redirect(request.POST.get("next") or "core:home")

