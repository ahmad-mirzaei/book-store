
from django import forms
from .models import Topic, Post


class TopicForm(forms.ModelForm):
    """فرم ایجاد موضوع جدید در انجمن"""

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
            "content": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 6,
                "placeholder": "موضوع خود را با جزئیات توضیح دهید",
            }),
            "code": forms.Textarea(attrs={
                "class": "form-control code-input",
                "rows": 8,
                "dir": "ltr",
                "placeholder": "کد پایتون خود را اینجا قرار دهید...",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = (
            self.fields["category"].queryset.filter(is_active=True)
        )

    def clean_code(self):
        return (self.cleaned_data.get("code") or "").strip()


class PostForm(forms.ModelForm):
    """فرم ثبت پاسخ متنی یا کد همراه با توضیحات اختیاری"""

    reply_type = forms.ChoiceField(
        choices=[
            ("text", "پاسخ متنی"),
            ("code", "ارسال کد"),
        ],
        widget=forms.HiddenInput(),
        initial="text",
    )

    class Meta:
        model = Post
        fields = ["content", "code"]

        labels = {
            "content": "توضیحات کد (اختیاری)",
            "code": "کد پایتون",
        }

        widgets = {
            "content": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "توضیحات کد را بنویسید (اختیاری)...",
            }),
            "code": forms.Textarea(attrs={
                "class": "form-control code-input",
                "rows": 8,
                "dir": "ltr",
                "placeholder": "کد پایتون خود را وارد کنید...",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["content"].required = False
        self.fields["code"].required = False

    def clean(self):
        cleaned_data = super().clean()

        reply_type = cleaned_data.get("reply_type")
        content = (cleaned_data.get("content") or "").strip()
        code = (cleaned_data.get("code") or "").strip()

        if reply_type == "text":
            if not content:
                self.add_error(
                    "content",
                    "لطفاً متن پاسخ را وارد کنید."
                )

            cleaned_data["code"] = ""

        elif reply_type == "code":
            if not code:
                self.add_error(
                    "code",
                    "لطفاً کد پایتون را وارد کنید."
                )

            # متن توضیحات اختیاری است و حذف نمی‌شود.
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
