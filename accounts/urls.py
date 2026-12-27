from django.contrib.auth import views as auth_views
from django.urls import path
from . import views
app_name = "accounts"
urlpatterns = [
    path("signup/", views.phone_auth, name="signup"),
    path("login/", views.phone_auth, name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("address/add/", views.add_address, name="add_address"),
    path("address/<int:pk>/edit/", views.edit_address, name="edit_address"),
    path("address/<int:pk>/delete/", views.delete_address, name="delete_address"),
    path("address/cities/", views.province_cities, name="province_cities"),
]

