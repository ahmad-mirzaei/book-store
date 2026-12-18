
from django import forms

from .models import Ticket


class TicketCreateForm(forms.Form):

    subject = forms.CharField(
        max_length=200,
        label="موضوع تیکت",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "موضوع درخواست خود را بنویسید",
        })
    )

    category = forms.ChoiceField(
        choices=Ticket.Category.choices,
        label="دسته‌بندی",
        widget=forms.Select(attrs={
            "class": "form-select",
        })
    )

    message = forms.CharField(
        label="متن پیام",
        min_length=10,
        error_messages={
            "min_length": "متن پیام باید حداقل ۱۰ کاراکتر باشد.",
            "required": "لطفاً متن پیام را وارد کنید.",
        },
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 6,
            "placeholder": "مشکل یا درخواست خود را توضیح دهید...",
        })
    )


class TicketReplyForm(forms.Form):

    message = forms.CharField(
        label="متن پاسخ",
        min_length=2,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 5,
            "placeholder": "پاسخ خود را برای کاربر بنویسید...",
        })
    )



class TicketUserReplyForm(forms.Form):
    message = forms.CharField(
        label="متن پیام",
        min_length=2,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 5,
            "placeholder": "پیام خود را بنویسید...",
        })
    )