from django.urls import path
from . import views
app_name = "payments"
urlpatterns = [path("start/<int:order_id>/", views.start, name="start"), path("sandbox/<str:authority>/", views.sandbox, name="sandbox"), path("callback/", views.callback, name="callback")]
