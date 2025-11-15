from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.utils.translation import gettext_lazy as _
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('email', 'first_name', 'last_name', 'phone_number', 'ville', 'pays', 'date_of_birth')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

class CustomUserChangeForm(UserChangeForm):
    password = None  # Supprime le champ de mot de passe du formulaire de modification

    class Meta:
        model = CustomUser
        fields = (
            # Informations de base
            'email', 'first_name', 'last_name', 'date_of_birth',
            # Coordonnées
            'phone_number', 'adresse', 'code_postal', 'ville', 'pays',
            # Photo de profil
            'profile_picture'
        )
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'profile_picture': forms.FileInput(attrs={
                'accept': 'image/*',
                'class': 'hidden'
            })
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
            
        # Personnalisation des messages d'aide
        self.fields['profile_picture'].help_text = _('Format recommandé : JPG, PNG. Taille max : 2MB')
        self.fields['date_of_birth'].help_text = _('Format : JJ/MM/AAAA')
        
    def clean_profile_picture(self):
        profile_picture = self.cleaned_data.get('profile_picture')
        if profile_picture:
            if profile_picture.size > 2 * 1024 * 1024:  # 2MB
                raise forms.ValidationError(_('La taille de l\'image ne doit pas dépasser 2MB'))
        return profile_picture
