from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings

class Service(models.Model):
    name = models.CharField(_("Nom"), max_length=200)
    description = models.TextField(_("Description"))
    image = models.ImageField(_("Image"), upload_to='services/', null=True, blank=True)
    is_active = models.BooleanField(_("Actif"), default=True)
    processing_time = models.CharField(_("Délai de traitement"), max_length=100, blank=True)
    requirements = models.TextField(_("Prérequis"), blank=True)
    price_range = models.CharField(_("Fourchette de prix"), max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    SERVICE_TYPES = [
        ('visa', _('Visa')),
        ('flight', _("Billet d'avion")),
        ('cargo', _('Transport de marchandises')),
        ('other', _('Autre')),
    ]

    service_type = models.CharField(
        _("Type de service"),
        max_length=20,
        choices=SERVICE_TYPES,
        default='other'
    )
    required_fields = models.JSONField(
        _("Champs requis"),
        default=list,
        help_text=_("Liste des champs spécifiques requis pour ce service")
    )

    class Meta:
        verbose_name = _("Service")
        verbose_name_plural = _("Services")
        ordering = ['-created_at']

    def __str__(self):
        return self.name

class ServiceRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', _('En attente')),
        ('processing', _('En traitement')),
        ('completed', _('Terminé')),
        ('cancelled', _('Annulé')),
    ]

    CONTACT_CHOICES = [
        ('email', _('Email')),
        ('phone', _('Téléphone')),
        ('whatsapp', _('WhatsApp')),
    ]

    # Champs de base
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='service_requests')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='requests')
    status = models.CharField(_("Statut"), max_length=20, choices=STATUS_CHOICES, default='pending')
    description = models.TextField(_("Description de la demande"))
    preferred_contact_method = models.CharField(
        _("Méthode de contact préférée"), 
        max_length=20, 
        choices=CONTACT_CHOICES,
        default='email'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Champs spécifiques pour les visas
    passport_number = models.CharField(_("Numéro de passeport"), max_length=50, blank=True)
    travel_dates = models.CharField(_("Dates de voyage"), max_length=100, blank=True)

    # Champs spécifiques pour les billets d'avion
    departure_city = models.CharField(_("Ville de départ"), max_length=100, blank=True)
    arrival_city = models.CharField(_("Ville d'arrivée"), max_length=100, blank=True)
    travel_class = models.CharField(_("Classe de voyage"), max_length=50, blank=True)

    # Champs spécifiques pour le transport de marchandises
    goods_description = models.TextField(_("Description des marchandises"), blank=True)
    weight = models.CharField(_("Poids"), max_length=50, blank=True)
    dimensions = models.CharField(_("Dimensions"), max_length=100, blank=True)

    class Meta:
        verbose_name = _("Demande de service")
        verbose_name_plural = _("Demandes de services")
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.service.name} - {self.client.email} ({self.get_status_display()})"

    def get_specific_fields(self):
        """Retourne les champs spécifiques remplis selon le type de service"""
        service_type = self.service.service_type
        if service_type == 'visa':
            return {
                'passport_number': self.passport_number,
                'travel_dates': self.travel_dates
            }
        elif service_type == 'flight':
            return {
                'departure_city': self.departure_city,
                'arrival_city': self.arrival_city,
                'travel_class': self.travel_class
            }
        elif service_type == 'cargo':
            return {
                'goods_description': self.goods_description,
                'weight': self.weight,
                'dimensions': self.dimensions
            }
        return {}

    def get_timeline(self):
        """Retourne l'historique des changements de statut"""
        return self.comments.filter(
            comment__startswith='Statut changé de'
        ).order_by('created_at')

    def get_status_display(self, status=None):
        """
        Retourne l'affichage d'un statut spécifique ou du statut actuel
        """
        if status is None:
            status = self.status
        return dict(self.STATUS_CHOICES).get(status, status)

class ServiceRequestComment(models.Model):
    request = models.ForeignKey(ServiceRequest, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment = models.TextField(_("Commentaire"))
    is_internal = models.BooleanField(_("Note interne"), default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class Visitor(models.Model):
    """Modèle pour tracker les visiteurs du site"""
    ip_address = models.GenericIPAddressField(_("Adresse IP"))
    user_agent = models.TextField(_("User Agent"), blank=True)
    country = models.CharField(_("Pays"), max_length=100, blank=True)
    city = models.CharField(_("Ville"), max_length=100, blank=True)
    region = models.CharField(_("Région"), max_length=100, blank=True)
    timezone = models.CharField(_("Fuseau horaire"), max_length=50, blank=True)
    isp = models.CharField(_("Fournisseur d'accès"), max_length=200, blank=True)
    device_type = models.CharField(_("Type d'appareil"), max_length=50, blank=True)  # mobile, desktop, tablet
    browser = models.CharField(_("Navigateur"), max_length=100, blank=True)
    os = models.CharField(_("Système d'exploitation"), max_length=100, blank=True)
    language = models.CharField(_("Langue"), max_length=10, blank=True)
    referrer = models.URLField(_("Référent"), blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='visits'
    )
    session_key = models.CharField(_("Clé de session"), max_length=40, blank=True)
    first_visit = models.DateTimeField(_("Première visite"), auto_now_add=True)
    last_visit = models.DateTimeField(_("Dernière visite"), auto_now=True)
    visit_count = models.PositiveIntegerField(_("Nombre de visites"), default=1)
    is_bot = models.BooleanField(_("Est un bot"), default=False)

    class Meta:
        verbose_name = _("Visiteur")
        verbose_name_plural = _("Visiteurs")
        ordering = ['-last_visit']
        indexes = [
            models.Index(fields=['ip_address', '-last_visit']),
            models.Index(fields=['session_key', '-last_visit']),
        ]

    def __str__(self):
        if self.user:
            return f"{self.user.email} - {self.ip_address}"
        return f"Visiteur anonyme - {self.ip_address}"


class PageView(models.Model):
    """Modèle pour tracker les pages visitées"""
    visitor = models.ForeignKey(Visitor, on_delete=models.CASCADE, related_name='page_views')
    url = models.URLField(_("URL"))
    path = models.CharField(_("Chemin"), max_length=500)
    method = models.CharField(_("Méthode HTTP"), max_length=10, default='GET')
    status_code = models.IntegerField(_("Code de statut"), default=200)
    referrer = models.URLField(_("Référent"), blank=True)
    duration = models.FloatField(_("Durée (secondes)"), null=True, blank=True)
    created_at = models.DateTimeField(_("Date de visite"), auto_now_add=True)

    class Meta:
        verbose_name = _("Vue de page")
        verbose_name_plural = _("Vues de pages")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['path', '-created_at']),
        ]

    def __str__(self):
        return f"{self.visitor} - {self.path} - {self.created_at}"