import re

from django import forms
from .models import Topic, Post



class TopicForm(forms.ModelForm):
    """فرم ایجاد موضوع جدید در انجمن"""

    content = forms.CharField(
        label="متن موضوع",
        required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 6,
            "placeholder": "موضوع خود را با جزئیات توضیح دهید",
        })
    )

    class Meta:
        model = Topic
        fields = ["category", "title", "content", "code"]

        labels = {
            "category": "دسته‌بندی",
            "title": "عنوان موضوع",
            "content": "متن موضوع",
            "code": "کد پایتون (اختیاری)",
        }

        widgets = {
            "category": forms.Select(attrs={
                "class": "form-select",
            }),
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "عنوان پرسش یا موضوع را وارد کنید",
            }),
            "code": forms.Textarea(attrs={
                "class": "form-control code-input",
                "rows": 8,
                "dir": "ltr",
                "placeholder": "کد پایتون خود را اینجا قرار دهید",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "انتخاب دسته‌بندی"

        self.fields["category"].queryset = (
            self.fields["category"].queryset.filter(is_active=True)
        )

    def clean_code(self):
        return (self.cleaned_data.get("code") or "").strip()


class PostForm(forms.ModelForm):
    """فرم ثبت پاسخ: کد پایتون و/یا توضیحات (حداقل یکی)"""

    MAX_CODE_LENGTH = 20000

    class Meta:
        model = Post
        fields = ["code", "content"]

        labels = {
            "code": "کد پایتون",
            "content": "توضیحات (اختیاری)",
        }

        widgets = {
            "code": forms.Textarea(attrs={
                "class": "form-control code-input",
                "rows": 10,
                "dir": "ltr",
                "wrap": "off",
                "spellcheck": "false",
                "autocomplete": "off",
                "placeholder": "کد پایتون خود را اینجا بنویسید...",
            }),
            "content": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "توضیحات کد را بنویسید (اختیاری)...",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["code"].required = False
        self.fields["code"].strip = False  # تورفتگی خط اول حفظ شود
        self.fields["content"].required = False

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").replace("\r\n", "\n")
        code = re.sub(r"\A(?:[ \t]*\n)+", "", code).rstrip()

        if len(code) > self.MAX_CODE_LENGTH:
            raise forms.ValidationError(
                f"کد نباید بیشتر از {self.MAX_CODE_LENGTH} کاراکتر باشد."
            )
        return code

    def clean(self):
        cleaned_data = super().clean()
        code = cleaned_data.get("code") or ""
        content = (cleaned_data.get("content") or "").strip()

        if not code.strip() and not content:
            raise forms.ValidationError(
                "حداقل یکی از دو بخش کد یا توضیحات را پر کنید."
            )

        cleaned_data["content"] = content
        return cleaned_data


class VoteForm(forms.Form):
    """فرم ثبت رأی مثبت یا منفی"""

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


class TopicSearchForm(forms.Form):
    """فرم جست‌وجو در موضوعات انجمن"""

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
        return self.cleaned_data["query"].strip()