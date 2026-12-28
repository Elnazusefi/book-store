from django.urls import path
from . import views
app_name = "wishlist"
urlpatterns = [path("toggle/<int:edition_id>/", views.toggle, name="toggle")]
