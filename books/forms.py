from django import forms
from .models import BookReview


class BookReviewForm(forms.ModelForm):
    RATING_CHOICES = [(5, "۵ ستاره - عالی"), (4, "۴ ستاره - خوب"), (3, "۳ ستاره - متوسط"), (2, "۲ ستاره - ضعیف"), (1, "۱ ستاره - خیلی ضعیف"), ]
    rating = forms.ChoiceField( choices=RATING_CHOICES, label="امتیاز شما", widget=forms.Select(attrs={"class": "form-select"}))
    comment = forms.CharField(label="متن نظر", widget=forms.Textarea(attrs={"class": "form-control", "rows": 4,
"placeholder": "نظر خود را درباره این کتاب بنویسید..."}))

    class Meta:
        model = BookReview
        fields = ["rating", "comment"]