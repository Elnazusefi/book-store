from django.contrib import admin
from .models import Article
@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "published_at", "is_published", "is_featured"); list_filter = ("is_published", "is_featured"); search_fields = ("title", "excerpt"); prepopulated_fields = {"slug": ("title",)}

# Register your models here.
