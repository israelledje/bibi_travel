from django import forms
from django.utils.translation import gettext_lazy as _
import json
from .models import Service, ServiceRequest, ServiceRequestComment

class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = [
            'name', 'description', 'image', 'is_active', 
            'processing_time', 'requirements', 'price_range',
            'service_type', 'required_fields'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Nom du service')
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': _('Description détaillée du service')
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'processing_time': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Ex: 5-7 jours ouvrables')
            }),
            'requirements': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Liste des prérequis ou documents nécessaires')
            }),
            'price_range': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Ex: 50 000 - 100 000 FCFA')
            }),
            'service_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'required_fields': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': _('Format JSON: ["champ1", "champ2"] ou laissez vide')
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].required = True
        self.fields['name'].required = True
        # Rendre required_fields optionnel et aider avec le format JSON
        self.fields['required_fields'].required = False
        if self.instance and self.instance.pk and self.instance.required_fields:
            # Afficher le JSON formaté pour l'édition
            self.fields['required_fields'].initial = json.dumps(self.instance.required_fields, indent=2, ensure_ascii=False)
    
    def clean_required_fields(self):
        """Valide et nettoie le champ required_fields (JSON)"""
        data = self.cleaned_data.get('required_fields', '')
        
        # Si c'est déjà une liste (cas de l'édition avec JSONField)
        if isinstance(data, list):
            return data
        
        # Si c'est vide ou None
        if not data:
            return []
        
        # Si c'est une chaîne, essayer de la parser
        if isinstance(data, str):
            if data.strip() == '':
                return []
            
            try:
                # Essayer de parser le JSON
                parsed = json.loads(data)
                # S'assurer que c'est une liste
                if not isinstance(parsed, list):
                    raise forms.ValidationError(_('Le format doit être une liste JSON, ex: ["champ1", "champ2"]'))
                return parsed
            except json.JSONDecodeError:
                raise forms.ValidationError(_('Format JSON invalide. Utilisez le format: ["champ1", "champ2"]'))
        
        # Par défaut, retourner une liste vide
        return []

class ServiceRequestForm(forms.ModelForm):
    class Meta:
        model = ServiceRequest
        fields = [
            'service', 'description', 'preferred_contact_method',
            # Champs pour visa
            'passport_number', 'travel_dates',
            # Champs pour vols
            'departure_city', 'arrival_city', 'travel_class',
            # Champs pour transport
            'goods_description', 'weight', 'dimensions'
        ]
        widgets = {
            'arrival_city': forms.TextInput(attrs={'readonly': 'readonly'}),
            'travel_dates': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Définir Dubai comme ville d'arrivée par défaut
        self.fields['arrival_city'].initial = 'Dubai'
        self.fields['arrival_city'].widget.attrs['readonly'] = True

        # Personnaliser les messages d'aide
        self.fields['preferred_contact_method'].help_text = _('Choisissez votre moyen de contact préféré pour le suivi de votre demande')
        self.fields['travel_class'].help_text = _('Sélectionnez la classe de voyage souhaitée')

class ServiceCommentForm(forms.ModelForm):
    class Meta:
        model = ServiceRequestComment
        fields = ['comment', 'is_internal']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3}),
        } 