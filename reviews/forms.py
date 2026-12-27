from django import forms
from .models import Review
class ReviewForm(forms.ModelForm):
    class Meta: model = Review; fields = ("rating", "body"); widgets = {"rating": forms.Select(choices=[(5, "عالی"), (4, "خیلی خوب"), (3, "خوب"), (2, "بد"), (1, "خیلی بد")]), "body": forms.Textarea(attrs={"rows": 4})}
    def __init__(self, *args, **kwargs): super().__init__(*args, **kwargs); [field.widget.attrs.update({"class": "form-control"}) for field in self.fields.values()]

