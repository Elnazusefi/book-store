from django.contrib import admin
from .models import Payment
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin): list_display = ("order", "amount", "status", "ref_id", "created_at"); list_filter = ("status",); readonly_fields = ("authority", "raw_response")

# Register your models here.
