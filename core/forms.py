from django import forms
from .models import ContactMessage, NewsletterSubscription

class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values(): field.widget.attrs["class"] = "form-control"

class ContactForm(StyledModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "phone", "message")
        labels = {
            "name": "نام و نام خانوادگی",
            "phone": "شماره تماس",
            "message": "پیام شما",
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "autocomplete": "name",
                    "placeholder": "مثلا الناز یوسفی",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "autocomplete": "tel",
                    "dir": "ltr",
                    "inputmode": "tel",
                    "placeholder": "۰۹xxxxxxxxx",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "placeholder": "سوال خود را بنویسید...",
                    "rows": 5,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone"].required = True

    def save(self, commit=True):
        contact_message = super().save(commit=False)
        contact_message.subject = f"پیام تماس از {contact_message.name}"
        if commit:
            contact_message.save()
        return contact_message


class NewsletterForm(StyledModelForm):
    class Meta: model = NewsletterSubscription; fields = ("email",)

