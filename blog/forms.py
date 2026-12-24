from django import forms

from .models import Article


class ArticleForm(forms.ModelForm):

    class Meta:
        model = Article
        fields = [
            "title",
            "title_en",
            "category",
            "excerpt",
            "content",
            "cover",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "عنوان مقاله",
            }),
            "title_en": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "مثلاً Artificial Intelligence and Humans",
                "dir": "ltr",
            }),
            "category": forms.Select(attrs={
                "class": "form-select",
            }),
            "excerpt": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "خلاصه‌ای از مقاله بنویسید...",
            }),
            "content": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 20,
                "placeholder": ("لطفاً قبل از اضافه کردن متن راهنما را بخوانید"),
                "dir": "auto",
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
        self.fields["category"].empty_label = "انتخاب کنید"

    def clean_cover(self):
        cover = self.cleaned_data.get("cover")

        # فقط فایل تازه بارگذاری‌شده بررسی می‌شود
        if cover and hasattr(cover, "content_type") and cover.size > 2 * 1024 * 1024:
            raise forms.ValidationError("حجم تصویر باید حداکثر ۲ مگابایت باشد.")

        return cover
