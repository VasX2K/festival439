from django import forms
from django.utils import timezone
from festivals.models import Festival
from venues.models import Venue
from .models import TimeSlot


class ProgramFilterForm(forms.Form):
    q = forms.CharField(label='Поиск', max_length=160, required=False,
                        widget=forms.TextInput(attrs={'placeholder': 'Название или площадка'}))
    festival = forms.ModelChoiceField(label='Фестиваль', queryset=Festival.objects.all(), required=False,
                                      empty_label='Все фестивали')
    venue = forms.ModelChoiceField(label='Площадка', queryset=Venue.objects.all(), required=False,
                                   empty_label='Все площадки')
    date = forms.DateField(label='Дата', required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    status = forms.ChoiceField(label='Статус', choices=[('', 'Все статусы')] + TimeSlot.Status.choices,
                               required=False)
    sort = forms.ChoiceField(label='Порядок', required=False, choices=[
        ('start', 'Сначала ранние'), ('-start', 'Сначала поздние'), ('event__title', 'По названию'),
        ('venue__name', 'По площадке А–Я'), ('-venue__name', 'По площадке Я–А')])


class TimeSlotForm(forms.ModelForm):
    class Meta:
        model = TimeSlot
        fields = ['event', 'venue', 'start', 'end', 'status']
        widgets = {'start': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}),
                   'end': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['event'].queryset = self.fields['event'].queryset.select_related('festival')
        for field in ('start', 'end'):
            self.fields[field].input_formats = ['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S']
        self.fields['start'].help_text = 'Московское время. Дата должна входить в даты фестиваля.'


class AvailabilityForm(forms.Form):
    start = forms.DateTimeField(label='Начало', widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}))
    end = forms.DateTimeField(label='Окончание', widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}))
    guests = forms.IntegerField(label='Число гостей', min_value=1, initial=1)

    def clean(self):
        data = super().clean()
        if data.get('start') and data['start'] < timezone.now():
            self.add_error('start', 'Выберите время в будущем.')
        if data.get('start') and data.get('end') and data['end'] <= data['start']:
            self.add_error('end', 'Окончание должно быть позже начала.')
        return data
