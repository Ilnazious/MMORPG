# board/forms.py
from django import forms
from .models import Advert
from ckeditor_uploader.widgets import CKEditorUploadingWidget


class AdvertForm(forms.ModelForm):
    class Meta:
        model = Advert
        fields = ['title', 'text', 'categoryType']
        widgets = {
            'text': CKEditorUploadingWidget(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['text'].widget.attrs.update({'class': 'ckeditor'})