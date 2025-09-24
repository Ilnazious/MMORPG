# board/forms.py
from django import forms
from .models import Advert, Profile, Response
from ckeditor_uploader.widgets import CKEditorUploadingWidget

from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import OneTimeCode


class AdvertForm(forms.ModelForm):
    class Meta:
        model = Advert
        fields = ['title', 'text', 'categoryType']
        widgets = {
            'text': forms.Textarea(attrs={'class': 'ckeditor'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['text'].widget.attrs.update({'class': 'ckeditor'})

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Пользователь с таким email уже существует')
        return email

class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Имя пользователя или Email')

# Форма для фильтрации откликов
class ResponseFilterForm(forms.Form):
    advert = forms.ModelChoiceField(
        queryset=Advert.objects.none(),
        required=False,
        empty_label="Все объявления",
        label="Фильтр по объявлениям"
    )
    status = forms.ChoiceField(
        choices=[('', 'Все статусы')] + list(Response.STATUS_CHOICES),
        required=False,
        label="Фильтр по статусу"
    )