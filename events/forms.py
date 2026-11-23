from django import forms
from .models import Event


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['festival', 'title', 'kind', 'expected_guests', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 3:
            raise forms.ValidationError('В названии должно быть не меньше 3 символов.')
        return title
