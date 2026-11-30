
from django import forms

from accounts.models import ResidentCategory
from .models import Notice


class NoticeForm(forms.ModelForm):

    class Meta:
        model = Notice

        fields = [
            'title',
            'message',
            'target_category',
            'is_published',
            'is_active',
            'expires_at',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter notice title'
            }),

            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Write the notice message here'
            }),

            'target_category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'is_published': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),

            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),

            'expires_at': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['target_category'].queryset = (
            ResidentCategory.objects.filter(is_active=True)
        )

        self.fields['target_category'].empty_label = (
            'All resident categories'
        )
