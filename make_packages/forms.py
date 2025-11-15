from django import forms
from .models import TravelPackage, Service, PackageBooking
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP

class TravelPackageForm(forms.ModelForm):
    promotion_percentage = forms.DecimalField(
        required=False,
        min_value=Decimal('0'),
        max_value=Decimal('100'),
        label="Pourcentage de réduction",
        widget=forms.NumberInput(attrs={
            'class': 'promotion-field',
            'min': 0,
            'max': 100,
            'step': '0.1',
            'placeholder': 'Ex: 15 pour 15%'
        })
    )

    services = forms.ModelMultipleChoiceField(
        queryset=Service.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Services inclus"
    )

    class Meta:
        model = TravelPackage
        fields = [
            'title', 'description', 'price', 'image', 'available',
            'validity_start', 'validity_end', 'services',
            'has_promotion', 'promotion_price', 'promotion_text',
            'destination', 'duration', 'max_travelers', 'featured',
            'category'
        ]
        widgets = {
            'validity_start': forms.DateInput(attrs={'type': 'date'}),
            'validity_end': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(),
            'promotion_text': forms.TextInput(attrs={'placeholder': 'Ex: -20%, Early Bird, etc.'}),
            'duration': forms.NumberInput(attrs={'min': 1}),
            'max_travelers': forms.NumberInput(attrs={'min': 1}),
            'has_promotion': forms.CheckboxInput(attrs={'class': 'promotion-toggle'}),
            'promotion_price': forms.NumberInput(attrs={'class': 'promotion-field', 'min': 0}),
        }

    def __init__(self, *args, **kwargs):
        instance = kwargs.get('instance')
        super().__init__(*args, **kwargs)
        instance = instance or getattr(self, 'instance', None)
        
        # Rendre les champs de promotion conditionnels
        self.fields['promotion_price'].required = False
        self.fields['promotion_text'].required = False
        
        # Si nous sommes en mode modification
        if instance:
            # Pré-sélectionner les services et la catégorie
            self.initial['services'] = instance.services.all()
            self.initial['category'] = instance.category
            
            # Initialiser les champs de promotion
            self.initial['has_promotion'] = instance.has_promotion
            self.initial['promotion_price'] = instance.promotion_price
            self.initial['promotion_text'] = instance.promotion_text

            if instance.price and instance.promotion_price:
                try:
                    discount = ((Decimal(instance.price) - Decimal(instance.promotion_price)) / Decimal(instance.price)) * Decimal('100')
                    self.initial['promotion_percentage'] = discount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                except (ArithmeticError, ZeroDivisionError):
                    self.initial['promotion_percentage'] = None
            
            # Ajouter des classes pour le style
            for field in self.fields.values():
                if isinstance(field.widget, (forms.TextInput, forms.NumberInput, forms.DateInput)):
                    field.widget.attrs.update({'class': 'form-input'})

        # Appliquer les classes de style par défaut pour les nouveaux champs si nécessaire
        percentage_field = self.fields.get('promotion_percentage')
        if percentage_field:
            percentage_field.widget.attrs.setdefault('class', 'form-input promotion-field')


    def clean(self):
        cleaned_data = super().clean()
        has_promotion = cleaned_data.get('has_promotion')
        promotion_price = cleaned_data.get('promotion_price')
        promotion_percentage = cleaned_data.get('promotion_percentage')
        price = cleaned_data.get('price')
        validity_start = cleaned_data.get('validity_start')
        validity_end = cleaned_data.get('validity_end')

        # Validation des dates
        if validity_start and validity_end:
            if validity_start >= validity_end:
                raise forms.ValidationError("La date de début doit être antérieure à la date de fin.")
            if validity_start < timezone.now().date():
                raise forms.ValidationError("La date de début ne peut pas être dans le passé.")

        # Validation de la promotion
        if has_promotion:
            if price is None or price <= 0:
                raise forms.ValidationError("Veuillez renseigner un prix de base supérieur à zéro avant d'ajouter une promotion.")

            if not promotion_price and promotion_percentage is not None and price:
                discount_amount = (Decimal(price) * Decimal(promotion_percentage) / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                promotion_price = (Decimal(price) - discount_amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                cleaned_data['promotion_price'] = promotion_price
            if not promotion_price:
                raise forms.ValidationError("Le prix promotionnel est requis lorsqu'une promotion est active.")
            if promotion_price >= price:
                raise forms.ValidationError("Le prix promotionnel doit être inférieur au prix normal.")
            if promotion_percentage is None and price:
                try:
                    computed_percentage = ((Decimal(price) - Decimal(promotion_price)) / Decimal(price)) * Decimal('100')
                    cleaned_data['promotion_percentage'] = computed_percentage.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                except (ArithmeticError, ZeroDivisionError):
                    cleaned_data['promotion_percentage'] = None
            if promotion_percentage is not None:
                if promotion_percentage >= 100:
                    raise forms.ValidationError("Le pourcentage de réduction doit être inférieur à 100%.")
                if promotion_percentage <= 0:
                    raise forms.ValidationError("Le pourcentage de réduction doit être supérieur à 0%.")

            if not cleaned_data.get('promotion_text') and promotion_percentage is not None:
                # Ajoute un texte de promotion par défaut basé sur le pourcentage
                normalized_percentage = Decimal(promotion_percentage).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                formatted_percentage = format(normalized_percentage, 'f').rstrip('0').rstrip('.')
                cleaned_data['promotion_text'] = f"-{formatted_percentage}%"

        return cleaned_data

    def save(self, commit=True):
        package = super().save(commit=False)
        if commit:
            package.save()
            # Sauvegarde des relations ManyToMany
            self.save_m2m()
        return package

class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['name', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class PackageBookingForm(forms.ModelForm):
    class Meta:
        model = PackageBooking
        fields = ['travel_date', 'number_of_travelers']
        widgets = {
            'travel_date': forms.DateInput(attrs={'type': 'date'}),
            'number_of_travelers': forms.NumberInput(attrs={'min': 1}),
        }

    def __init__(self, package=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.package = package

    def clean(self):
        cleaned_data = super().clean()
        travel_date = cleaned_data.get('travel_date')
        number_of_travelers = cleaned_data.get('number_of_travelers')

        if self.package:
            if travel_date:
                if travel_date < timezone.now().date():
                    raise ValidationError("La date de voyage ne peut pas être dans le passé.")
                if travel_date < self.package.validity_start or travel_date > self.package.validity_end:
                    raise ValidationError("La date de voyage doit être dans la période de validité du package.")

            if number_of_travelers and number_of_travelers > self.package.max_travelers:
                raise ValidationError(f"Le nombre maximum de voyageurs pour ce package est de {self.package.max_travelers}.")

        return cleaned_data
