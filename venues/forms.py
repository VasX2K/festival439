from django import forms
from .models import Venue


class VenueForm(forms.ModelForm):
    class Meta:
        model = Venue
        fields = ['name', 'capacity', 'address', 'description', 'image']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}
