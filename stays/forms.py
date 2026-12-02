from django import forms
from django.utils import timezone

from .models import Visitor


class ResidentVisitorRequestForm(forms.ModelForm):
    expected_visit_at = forms.DateTimeField(
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local', 'class': 'form-control'}
        ),
        label='Expected visit date and time'
    )

    class Meta:
        model = Visitor
        fields = (
            'visitor_name',
            'relationship',
            'phone_number',
            'purpose',
            'expected_visit_at',
        )
        widgets = {
            'visitor_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Visitor full name'}),
            'relationship': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Parent, sibling, friend, etc.'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Visitor phone number'}),
            'purpose': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Purpose of visit'}),
        }

    def clean_expected_visit_at(self):
        value = self.cleaned_data['expected_visit_at']
        if value <= timezone.now():
            raise forms.ValidationError('Expected visit date and time must be in the future.')
        return value
