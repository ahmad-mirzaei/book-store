from django import forms
import re
from django.contrib.auth.password_validation import validate_password
from .models import User
from io import BytesIO
from PIL import Image
from django.core.files.base import ContentFile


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


class SetPasswordForm(forms.Form):
    password1 = forms.CharField(
        label="رمز عبور",
        min_length=8,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "رمز عبور را وارد کنید",
        })
    )

    password2 = forms.CharField(
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "رمز عبور را دوباره وارد کنید",
        })
    )


    def clean(self):
        cleaned_data = super().clean()

        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            self.add_error(
                "password2",
                "رمزهای عبور یکسان نیستند."
            )

        if password1:
            try:
                validate_password(password1)
            except forms.ValidationError as error:
                self.add_error("password1", error)

        return cleaned_data

    def clean_password1(self):
        password = self.cleaned_data["password1"]

        if not password.isascii():
            raise forms.ValidationError(
            "رمز عبور باید فقط با حروف انگلیسی، اعداد و نمادها نوشته شود."
            )

        return password



class RegistrationForm(SetPasswordForm):
    first_name = forms.CharField(
        max_length=150,
        label="نام",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "نام خود را وارد کنید",
        })
    )

    last_name = forms.CharField(
        max_length=150,
        label="نام خانوادگی",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "نام خانوادگی خود را وارد کنید",
        })
    )

    field_order = [
        "first_name",
        "last_name",
        "password1",
        "password2",
    ]



class LoginForm(forms.Form):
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

    password = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={
            "placeholder": "رمز عبور",
            "class": "form-control",
        })
    )

    def clean_password(self):
        password = self.cleaned_data["password"]

        if not password.isascii():
            raise forms.ValidationError(
                "رمز عبور باید فقط با حروف انگلیسی، اعداد و نمادها نوشته شود."
            )

        return password

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()

        if not re.fullmatch(r"09\d{9}", phone):
            raise forms.ValidationError("شماره موبایل معتبر نیست.")

        return phone



class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            "full_name",
            "profile_image",
            "province",
            "city",
            "address",
            "postal_code",
        ]
        labels = {
            "full_name": "نام و نام خانوادگی",
            "province": "استان",
            "city": "شهر",
            "address": "آدرس دقیق",
            "postal_code": "کد پستی",
        }
        widgets = {
            "full_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "نام و نام خانوادگی",
            }),
            "province": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "استان",
            }),
            "city": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "شهر",
            }),
            "address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "آدرس دقیق محل سکونت",
            }),
            "postal_code": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "کد پستی ۱۰ رقمی",
                "dir": "ltr",
            }),
            "profile_image": forms.FileInput(attrs={
            "class": "form-control",
            "accept": "image/*",
            }),
        }

    def clean_postal_code(self):
        postal_code = self.cleaned_data.get("postal_code", "").strip()

        if postal_code and (
            len(postal_code) != 10 or not postal_code.isascii()
            or not postal_code.isdigit()
        ):
            raise forms.ValidationError("کد پستی باید ۱۰ رقم انگلیسی باشد.")

        return postal_code
    
    
    
    def clean_profile_image(self):
        image = self.cleaned_data.get("profile_image")

        # اگر فایل جدیدی آپلود نشده، تصویر قبلی را دست‌نخورده نگه دار
        uploaded_image = self.files.get("profile_image")
        if not uploaded_image:
            return image

        if uploaded_image.size > 2 * 1024 * 1024:
            raise forms.ValidationError(
                "حجم تصویر نباید بیشتر از ۲ مگابایت باشد."
            )

        try:
            img = Image.open(uploaded_image)
            img.verify()

            uploaded_image.seek(0)
            img = Image.open(uploaded_image)

            if img.width > 5000 or img.height > 5000:
                raise forms.ValidationError(
                    "ابعاد تصویر بیش از حد مجاز است."
                )

            img = img.convert("RGB")
            img.thumbnail((500, 500))

            output = BytesIO()
            img.save(output, format="JPEG", quality=75, optimize=True)

            compressed_image = ContentFile(
                output.getvalue(),
                name="profile.jpg"
            )

            return compressed_image

        except forms.ValidationError:
            raise
        except Exception:
            raise forms.ValidationError(
                "فایل انتخاب‌شده یک تصویر معتبر نیست."
            )