from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Address, OTPChallenge, User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ("phone",); list_display = ("phone", "email", "first_name", "last_name", "is_staff", "is_active")
    fieldsets = ((None, {"fields": ("phone", "password")}), ("اطلاعات شخصی", {"fields": ("first_name", "last_name", "email", "birth_date", "avatar")}), ("دسترسی‌ها", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}), ("تاریخ‌ها", {"fields": ("last_login", "date_joined")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("phone", "email", "password1", "password2", "is_staff", "is_active")}),)
    search_fields = ("phone", "email", "first_name", "last_name")
admin.site.register(Address)
admin.site.register(OTPChallenge)

# Register your models here.
