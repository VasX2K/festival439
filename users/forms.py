from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import User


class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Логин', widget=forms.TextInput(attrs={'autofocus': True}))


class UniqueEmailMixin:
    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Этот адрес уже используется.')
        return email


class RegistrationForm(UniqueEmailMixin, UserCreationForm):
    email = forms.EmailField(label='Электронная почта')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'name', 'email')


class ProfileForm(UniqueEmailMixin, forms.ModelForm):
    email = forms.EmailField(label='Электронная почта')

    class Meta:
        model = User
        fields = ('name', 'email')
