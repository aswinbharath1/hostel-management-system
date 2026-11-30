
from django import forms
from django.contrib.auth import get_user_model

from .models import Visitor

User = get_user_model()


class VisitorForm(forms.ModelForm):
    class Meta:
        model = Visitor
        fields = (
            'visitor_name',
            'phone_number',
            'relationship',
            'resident',
            'purpose',
        )

        widgets = {
            'visitor_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter visitor name',
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number',
            }),
            'relationship': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Father, Mother, Friend, etc.',
            }),
            'resident': forms.Select(attrs={
                'class': 'form-select',
            }),
            'purpose': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Purpose of visit',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['resident'].queryset = User.objects.filter(
            role=User.Role.RESIDENT
        ).order_by('username')
