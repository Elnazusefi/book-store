from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls), path("", include("core.urls")), path("account/", include("accounts.urls")),
    path("books/", include("catalog.urls")), path("articles/", include("articles.urls")), path("reviews/", include("reviews.urls")),
    path("cart/", include("cart.urls")), path("wishlist/", include("wishlist.urls")), path("orders/", include("orders.urls")),
    path("payment/", include("payments.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
admin.site.site_header = "مدیریت الی‌بوک"
admin.site.site_title = "پنل مدیریت الی‌بوک"
admin.site.index_title = "مدیریت فروشگاه"
admin.site.enable_nav_sidebar = True

