from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Article


def article_list(request):
    query = request.GET.get("q", "").strip()
    articles = Article.objects.select_related("author").filter(is_published=True)
    if query:
        articles = articles.filter(
            Q(title__icontains=query)
            | Q(excerpt__icontains=query)
            | Q(body__icontains=query)
            | Q(author__first_name__icontains=query)
            | Q(author__last_name__icontains=query)
        )

    context = {
        "page_obj": Paginator(articles, 9).get_page(request.GET.get("page")),
        "query": query,
    }
    return render(request, "articles/list.html", context)


def article_detail(request, slug):
    article = get_object_or_404(
        Article.objects.select_related("author"), slug=slug, is_published=True
    )
    latest_articles = (
        Article.objects.filter(is_published=True)
        .exclude(pk=article.pk)
        .only("title", "slug", "image", "image_url", "published_at")[:4]
    )
    return render(
        request,
        "articles/detail.html",
        {"article": article, "latest_articles": latest_articles},
    )
