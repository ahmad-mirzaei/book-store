from django import forms

from .models import Article


class ArticleForm(forms.ModelForm):

    class Meta:
        model = Article
        fields = [
            "title",
            "category",
            "excerpt",
            "cover",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "عنوان مقاله",
            }),
            "category": forms.Select(attrs={
                "class": "form-select",
            }),
            "excerpt": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "خلاصه‌ای از مقاله بنویسید...",
            }),
            "cover": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": "image/*",
            }),
        }
        

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = (
            self.fields["category"].queryset.filter(is_active=True)
        )