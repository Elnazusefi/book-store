from django import forms
from .models import Order
class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            "recipient_name",
            "phone",
            "email",
            "province",
            "city",
            "postal_code",
            "address",
            "notes",
        )
        widgets = {
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "address": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(
                attrs={"rows": 3, "placeholder": "یادداشت ها درباره سفارش شما"}
            ),
        }

    def __init__(self, *args, **kwargs): super().__init__(*args, **kwargs); [field.widget.attrs.update({"class": "form-control"}) for field in self.fields.values()]

