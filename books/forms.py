
from django import forms
from .models import BookReview


class BookReviewForm(forms.ModelForm):

    RATING_CHOICES = [
        (5, "★"),
        (4, "★"),
        (3, "★"),
        (2, "★"),
        (1, "★"),
    ]

    rating = forms.TypedChoiceField(
        choices=RATING_CHOICES,
        coerce=int,
        label="امتیاز شما",
        widget=forms.RadioSelect(attrs={
            "class": "star-rating-input"
        })
    )

    comment = forms.CharField(
        label="متن نظر",
        min_length=10,
        max_length=2000,
        strip=True,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 4,
            "placeholder": "نظر خود را درباره این کتاب بنویسید..."
        })
    )

    class Meta:
        model = BookReview
        fields = ["rating", "comment"]
