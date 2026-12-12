
from django import forms
from .models import BookReview


class BookReviewForm(forms.ModelForm):

    comment = forms.CharField(
        label="متن نظر یا پرسش",
        min_length=10,
        max_length=2000,
        strip=True,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "نظر یا پرسش خود را بنویسید..."
        })
    )

    class Meta:
        model = BookReview
        fields = ["comment"]
