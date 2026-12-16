
from django import forms

from .models import ExerciseSubmission


class ExerciseSubmissionForm(forms.ModelForm):

    class Meta:
        model = ExerciseSubmission

        fields = [
            'code',
            'explanation',
        ]

        widgets = {
            'code': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 12,
                'dir': 'ltr',
                'placeholder': 'کد پاسخ خود را اینجا بنویسید...',
            }),

            'explanation': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'توضیحات اختیاری درباره راه‌حل...',
            }),
        }

        labels = {
            'code': 'کد پاسخ',
            'explanation': 'توضیحات راه‌حل',
        }

    def clean_code(self):
        code = self.cleaned_data.get('code', '').strip()

        if not code:
            raise forms.ValidationError(
                'وارد کردن کد پاسخ الزامی است.'
            )

        return code
