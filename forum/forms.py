from django import forms
from .models import Topic, Post, Report

class TopicForm(forms.ModelForm):
    """فرم ایجاد موضوع جدید در انجمن"""

    class Meta:
        model = Topic
        fields = ["category", "title", "content"]

        labels = {
            "category": "دسته‌بندی",
            "title": "عنوان موضوع",
            "content": "متن موضوع",
        }

        widgets = {
            "category": forms.Select(attrs={
                "class": "form-select",
            }),
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "عنوان پرسش یا موضوع را وارد کنید",
            }),
            "content": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 6,
                "placeholder": "موضوع خود را با جزئیات توضیح دهید",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # فقط دسته‌بندی‌های فعال در فرم نمایش داده شوند
        self.fields["category"].queryset = (
            self.fields["category"].queryset.filter(is_active=True)
        )


class PostForm(forms.ModelForm):
    """فرم ثبت پاسخ یا پاسخ به یک پاسخ دیگر"""

    class Meta:
        model = Post
        fields = ["content"]

        labels = {
            "content": "متن پاسخ",
        }

        widgets = {
            "content": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "پاسخ خود را بنویسید...",
            }),
        }

    def clean_content(self):
        # جلوگیری از ثبت پاسخ خالی یا دارای فقط فاصله
        content = self.cleaned_data["content"].strip()

        if not content:
            raise forms.ValidationError("متن پاسخ نمی‌تواند خالی باشد.")

        return content



class VoteForm(forms.Form):
    """فرم ثبت رأی مثبت یا منفی برای پاسخ"""

    value = forms.TypedChoiceField(
        choices=[
            (1, "رأی مثبت"),
            (-1, "رأی منفی"),
        ],
        coerce=int,
        widget=forms.RadioSelect(attrs={
            "class": "form-check-input",
        }),
        label="نوع رأی",
        error_messages={
            "required": "لطفاً نوع رأی را انتخاب کنید.",
            "invalid_choice": "نوع رأی انتخاب‌شده معتبر نیست.",
        },
    )



class ReportForm(forms.ModelForm):
    """فرم ارسال گزارش تخلف برای موضوع یا پاسخ"""

    class Meta:
        model = Report
        fields = ["reason", "description"]

        labels = {
            "reason": "دلیل گزارش",
            "description": "توضیحات تکمیلی",
        }

        widgets = {
            "reason": forms.Select(attrs={
                "class": "form-select",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "در صورت نیاز، جزئیات بیشتری بنویسید...",
            }),
        }

def clean_description(self):
    # حذف فاصله‌های ابتدا و انتهای توضیحات
    description = self.cleaned_data.get("description", "").strip()

    # جلوگیری از ثبت توضیحات خالی
    if not description:
        return ""

    if len(description) > 2000:
        raise forms.ValidationError(
            "توضیحات نمی‌تواند بیشتر از ۲۰۰۰ کاراکتر باشد."
        )

    return description




class TopicSearchForm(forms.Form):
    """فرم جست‌وجو در عنوان و متن موضوعات انجمن"""

    query = forms.CharField(
        required=False,
        max_length=200,
        label="عبارت جست‌وجو",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "موضوع موردنظر را جست‌وجو کنید...",
        })
    )

    def clean_query(self):
        # حذف فاصله‌های اضافی عبارت جست‌وجو
        return self.cleaned_data["query"].strip()



