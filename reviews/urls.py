from django.urls import path
from . import views
app_name = "reviews"
urlpatterns = [path("add/<int:work_id>/", views.add, name="add")]
