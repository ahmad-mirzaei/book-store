
from django import forms
from .models import ContactMessage


class ContactMessageForm(forms.ModelForm):

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "subject", "message"]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "نام و نام خانوادگی"
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "example@email.com",
                "dir": "ltr"
            }),
            "subject": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "موضوع پیام"
            }),
            "message": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "پیام خود را بنویسید..."
            }),
        }

        labels = {
            "name": "نام و نام خانوادگی",
            "email": "آدرس ایمیل",
            "subject": "موضوع",
            "message": "متن پیام",
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if len(name) < 3:
            raise forms.ValidationError(
                "نام باید حداقل ۳ کاراکتر باشد."
            )

        return name

    def clean_subject(self):
        subject = self.cleaned_data["subject"].strip()

        if len(subject) < 3:
            raise forms.ValidationError(
                "موضوع پیام باید حداقل ۳ کاراکتر باشد."
            )

        return subject

    def clean_message(self):
        message = self.cleaned_data["message"].strip()

        if len(message) < 10:
            raise forms.ValidationError(
                "متن پیام باید حداقل ۱۰ کاراکتر باشد."
            )

        return message


class FooterFeedbackForm(forms.ModelForm):

    class Meta:
        model = ContactMessage
        fields = ["message"]

        widgets = {
            "message": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "پیشنهاد یا انتقاد خود را بنویسید...",
            }),
        }

    def clean_message(self):
        message = self.cleaned_data["message"].strip()

        if len(message) < 10:
            raise forms.ValidationError(
                "متن پیام باید حداقل ۱۰ کاراکتر باشد."
            )

        return message