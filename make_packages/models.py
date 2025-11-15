from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.contrib.auth.models import User
from django.conf import settings
from django.core.cache import cache
from django.utils.translation import gettext_lazy as _
from django.db.models.signals import post_save
from django.dispatch import receiver
from decimal import Decimal, ROUND_HALF_UP
import logging

logger = logging.getLogger(__name__)

class Service(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.name

class PackageCategory(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom")
    description = models.TextField(blank=True, verbose_name="Description")
    icon = models.CharField(
        max_length=50, 
        help_text="Classe FontAwesome (ex: fa-plane)",
        blank=True
    )

    class Meta:
        verbose_name = "Catégorie de package"
        verbose_name_plural = "Catégories de packages"

    def __str__(self):
        return self.name

class TravelPackage(models.Model):
    title = models.CharField(
        max_length=100,
        verbose_name=_("Titre"),
        help_text=_("Entrez le titre du package")
    )
    description = models.TextField(verbose_name="Description")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix")
    image = models.ImageField(upload_to='packages/', verbose_name="Image")
    available = models.BooleanField(
        default=True, 
        verbose_name="Disponible",
        help_text="Cochez pour rendre le package disponible à la réservation"
    )
    
    # Nouveaux champs
    validity_start = models.DateField(verbose_name="Date de début de validité")
    validity_end = models.DateField(verbose_name="Date de fin de validité")
    services = models.ManyToManyField(Service, verbose_name="Services inclus")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    has_promotion = models.BooleanField(default=False, verbose_name="En promotion")
    promotion_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True, 
        verbose_name="Prix promotionnel"
    )
    promotion_text = models.CharField(
        max_length=50, 
        blank=True, 
        verbose_name="Texte de promotion",
        help_text="Ex: -20%, Early Bird, etc."
    )
    # Ajout de nouveaux champs utiles
    slug = models.SlugField(
        max_length=100, 
        unique=True, 
        blank=True,
        help_text="URL conviviale pour le package"
    )
    destination = models.CharField(
        max_length=100,
        verbose_name="Destination"
    )
    duration = models.PositiveIntegerField(
        verbose_name="Durée (jours)",
        help_text="Durée du séjour en jours"
    )
    max_travelers = models.PositiveIntegerField(
        verbose_name="Nombre maximum de voyageurs",
        default=10
    )
    featured = models.BooleanField(
        default=False,
        verbose_name="Mis en avant"
    )
    category = models.ForeignKey(
        PackageCategory,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Catégorie"
    )

    class Meta:
        verbose_name = "Package de voyage"
        verbose_name_plural = "Packages de voyage"
        ordering = ['-created_at']
        permissions = [
            ("can_view_inactive_packages", "Peut voir les packages inactifs"),
            ("can_manage_promotions", "Peut gérer les promotions"),
            ("can_view_bookings", "Peut voir toutes les réservations"),
            ("can_manage_services", "Peut gérer les services"),
        ]

    def __str__(self):
        return self.title

    @property
    def is_valid(self):
        """
        Un package est valide si on n'est pas dans les 15 derniers jours 
        avant la fin de validité
        """
        today = timezone.now().date()
        days_until_end = (self.validity_end - today).days
        return days_until_end > 15
    
    @property
    def days_remaining(self):
        """Calcule le nombre de jours restants jusqu'à la date de fin"""
        if not self.validity_end:
            return None
        today = timezone.now().date()
        delta = self.validity_end - today
        return delta.days
    
    @property
    def is_flash_offer(self):
        """Vérifie si c'est une offre flash (15 jours ou moins)"""
        days = self.days_remaining
        return days is not None and days <= 15 and days >= 0

    @property
    def is_bookable(self):
        """
        Un package est réservable si :
        1. Il est marqué comme disponible
        2. La date de début n'est pas passée
        3. La date de fin n'est pas passée
        """
        today = timezone.now().date()
        return (
            self.available and 
            today <= self.validity_end and
            today <= self.validity_start
        )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Invalider le cache lors des modifications
        cache.delete(f'package_{self.slug}')
        cache.delete('packages_list')

    def clean(self):
        """Validation supplémentaire du modèle"""
        super().clean()
        today = timezone.now().date()
        
        if self.validity_start and self.validity_end:
            if self.validity_start >= self.validity_end:
                raise ValidationError({
                    'validity_start': "La date de début doit être antérieure à la date de fin."
                })

        if self.has_promotion and not self.promotion_price:
            raise ValidationError({
                'promotion_price': "Le prix promotionnel est requis lorsqu'une promotion est active."
            })

        if self.has_promotion and self.promotion_price >= self.price:
            raise ValidationError({
                'promotion_price': "Le prix promotionnel doit être inférieur au prix normal."
            })
    @property
    def discount_percentage(self):
        if self.has_promotion and self.promotion_price and self.price:
            try:
                price = Decimal(self.price)
                promo_price = Decimal(self.promotion_price)
                if price <= 0:
                    return 0
                discount = ((price - promo_price) / price) * Decimal('100')
                discount = discount.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
                discount_value = int(discount)
                if discount_value < 0:
                    return 0
                if discount_value > 100:
                    return 100
                return discount_value
            except (ArithmeticError, ZeroDivisionError, ValueError):
                return 0
        return 0

class PackageBooking(models.Model):
    package = models.ForeignKey(TravelPackage, on_delete=models.CASCADE)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # Utilisation de AUTH_USER_MODEL au lieu de User
        on_delete=models.CASCADE,
        verbose_name="Utilisateur"
    )
    booking_date = models.DateTimeField(auto_now_add=True)
    travel_date = models.DateField(verbose_name="Date de départ")
    number_of_travelers = models.PositiveIntegerField(verbose_name="Nombre de voyageurs")
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('confirmed', 'Confirmée'),
        ('paid', 'Payée'),
        ('cancelled', 'Annulée')
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Statut"
    )
    total_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        verbose_name="Prix total"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_status = self.status if self.pk else None

    def save(self, *args, **kwargs):
        status_changed = self.pk and self.status != self._original_status
        super().save(*args, **kwargs)
        
        if status_changed:
            try:
                from .tasks import send_booking_status_update
                send_booking_status_update.delay(self.pk, self.status)
                logger.info(f"Tâche d'envoi d'email programmée pour la réservation {self.pk}")
            except Exception as e:
                logger.error(f"Erreur lors de la programmation de l'envoi d'email: {str(e)}")

        self._original_status = self.status

@receiver(post_save, sender=PackageBooking)
def booking_post_save(sender, instance, created, **kwargs):
    if not created and hasattr(instance, '_original_status'):
        if instance.status != instance._original_status:
            logger.info(f"Statut de la réservation {instance.pk} changé de {instance._original_status} à {instance.status}")

class PackageImage(models.Model):
    package = models.ForeignKey(
        TravelPackage, 
        related_name='images',
        on_delete=models.CASCADE
    )
    image = models.ImageField(
        upload_to='packages/gallery/',
        verbose_name="Image"
    )
    is_main = models.BooleanField(
        default=False,
        verbose_name="Image principale"
    )
    caption = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Légende"
    )
