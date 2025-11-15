from django.db import models
from django.contrib.auth.models import AbstractUser, Group
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator
from .managers import CustomUserManager
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# Create your models here.

class Pays(models.TextChoices):
    CAMEROUN = 'CM', _('Cameroun')
    GABON = 'GA', _('Gabon')
    CONGO = 'CG', _('Congo')
    RDC = 'CD', _('République démocratique du Congo')
    TCHAD = 'TD', _('Tchad')
    RCA = 'CF', _('République centrafricaine')
    GUINEE_EQUATORIALE = 'GQ', _('Guinée équatoriale')

class Ville(models.TextChoices):
    YAOUNDE = 'YAO', _('Yaoundé')
    DOUALA = 'DLA', _('Douala')
    LIBREVILLE = 'LBV', _('Libreville')
    BRAZZAVILLE = 'BZV', _('Brazzaville')
    KINSHASA = 'KIN', _('Kinshasa')
    NDJAMENA = 'NDJ', _('N\'Djamena')
    BANGUI = 'BGI', _('Bangui')
    MALABO = 'MAL', _('Malabo')
    # Ajoutez d'autres grandes villes selon vos besoins

class CustomUser(AbstractUser):
    username = None  # Désactive le champ username
    email = models.EmailField(_('adresse e-mail'), unique=True)
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message=_("Le numéro de téléphone doit être au format : '+999999999'. Jusqu'à 15 chiffres autorisés.")
    )
    phone_number = models.CharField(validators=[phone_regex], max_length=17, blank=True)
    ville = models.CharField(max_length=3, choices=Ville.choices, blank=True)
    pays = models.CharField(max_length=2, choices=Pays.choices, blank=True)
    adresse = models.CharField(_('adresse'), max_length=255, blank=True)
    code_postal = models.CharField(_('code postal'), max_length=10, blank=True)
    email_confirmed = models.BooleanField(default=False)
    date_of_birth = models.DateField(_('date de naissance'), null=True, blank=True)
    profile_picture = models.ImageField(
        _('photo de profil'), 
        upload_to='profile_pics/',
        null=True, 
        blank=True
    )
    
    # Ajoutez d'autres champs personnalisés ici si nécessaire

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Email & Password sont requis par défaut.

    objects = CustomUserManager()  # Ajoutez cette ligne

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        try:
            is_new = self._state.adding
            super().save(*args, **kwargs)
            if is_new:
                logger.info(f"Nouvel utilisateur créé : {self.email} (ID: {self.id})")
                self.assign_default_group()
            else:
                logger.info(f"Utilisateur mis à jour : {self.email} (ID: {self.id})")
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde de l'utilisateur {self.email}: {str(e)}")
            raise

    def assign_default_group(self):
        if self.is_superuser:
            admin_group, _ = Group.objects.get_or_create(name='Administrateurs')
            self.groups.add(admin_group)
        else:
            client_group, _ = Group.objects.get_or_create(name='Clients')
            self.groups.add(client_group)
        self.save()

    def delete(self, *args, **kwargs):
        logger.info(f"Suppression de l'utilisateur : {self.email} (ID: {self.id})")
        super().delete(*args, **kwargs)

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def get_age(self):
        if self.date_of_birth:
            from datetime import date
            today = date.today()
            return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return None

    def get_ville_display(self):
        """Retourne le nom complet de la ville"""
        return dict(self.Ville.choices).get(self.ville, '')

    def get_pays_display(self):
        """Retourne le nom complet du pays"""
        return dict(self.Pays.choices).get(self.pays, '')

    def get_profile_picture_url(self):
        """Retourne l'URL de la photo de profil ou l'image par défaut"""
        if self.profile_picture:
            return self.profile_picture.url
        return settings.STATIC_URL + 'images/avatars/default-avatar.jpg'
