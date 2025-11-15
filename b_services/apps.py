from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class BServicesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'b_services'
    verbose_name = _('Services')

    def ready(self):
        import b_services.signals  # import des signaux si nécessaire
