from django.contrib import admin
from .models import Order, OrderItem
class OrderItemInline(admin.TabularInline): model = OrderItem; extra = 0; readonly_fields = ("edition", "title", "publisher", "unit_price", "quantity")
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin): list_display = ("number", "user", "status", "total", "created_at"); list_filter = ("status",); search_fields = ("number", "user__email", "email", "recipient_name"); inlines = [OrderItemInline]

# Register your models here.
