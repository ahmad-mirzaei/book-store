from django import forms
import re


class PhoneForm(forms.Form):
    phone = forms.CharField(
        max_length=11,
        min_length=11,
        label="شماره موبایل",
        widget=forms.TextInput(attrs={
            "placeholder": "09xxxxxxxxx",
            "class": "form-control",
            "dir": "ltr",
        })
    )

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()

        if not re.fullmatch(r"09\d{9}", phone):
            raise forms.ValidationError(
                "شماره موبایل باید با 09 شروع شود و ۱۱ رقم باشد."
            )

        return phone