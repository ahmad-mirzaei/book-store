
from django import forms

from .models import ExerciseSubmission




class ExerciseSubmissionForm(forms.ModelForm):

    code = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 12,
            'dir': 'ltr',
            'placeholder': 'کد پاسخ خود را اینجا بنویسید...',
        })
    )

    explanation = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'توضیحات اختیاری درباره راه‌حل...',
        })
    )

    class Meta:
        model = ExerciseSubmission

        fields = [
            'code',
            'explanation',
        ]

        labels = {
            'code': 'کد پاسخ',
            'explanation': 'توضیحات راه‌حل',
        }

    def clean(self):
        cleaned_data = super().clean()

        code = (cleaned_data.get('code') or '').strip()
        explanation = (cleaned_data.get('explanation') or '').strip()

        cleaned_data['code'] = code
        cleaned_data['explanation'] = explanation

        if not code and not explanation:
            raise forms.ValidationError(
                'حداقل یکی از دو بخش کد یا توضیحات را پر کنید.'
            )

        return cleaned_data
