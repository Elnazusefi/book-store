from django.contrib import admin
from .models import Author, Category, Edition, Publisher, Translator, Work
class EditionInline(admin.TabularInline): model = Edition; extra = 0; fields = ("book_code", "publisher", "isbn", "price", "sale_price", "stock")
@admin.register(Work)
class WorkAdmin(admin.ModelAdmin):
    list_display = ("title_fa", "author", "category", "rating", "is_featured"); list_filter = ("category", "is_featured"); search_fields = ("title_fa", "title_en", "author__name"); prepopulated_fields = {"slug": ("title_fa",)}; inlines = [EditionInline]
@admin.register(Edition)
class EditionAdmin(admin.ModelAdmin):
    list_display = ("book_code", "work", "publisher", "display_current_price", "stock", "sold_count", "is_active"); list_filter = ("publisher", "cover_type", "is_active"); search_fields = ("work__title_fa", "isbn", "book_code"); filter_horizontal = ("translators",)

    @admin.display(description="قیمت فعلی", ordering="sale_price")
    def display_current_price(self, obj):
        return obj.current_price
for model in (Author, Category, Publisher, Translator): admin.site.register(model)

# Register your models here.
