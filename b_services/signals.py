from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.cache import cache
from .models import ServiceRequest, Service
from .tasks import notify_status_change
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=ServiceRequest)
def handle_service_request_update(sender, instance, created, **kwargs):
    """
    Signal pour gérer les mises à jour des demandes de service
    """
    try:
        # Invalider le cache des demandes pour ce client
        cache_key = f'service_requests_user_{instance.client.id}'
        cache.delete(cache_key)
        
        # Invalider le cache des statistiques si c'est une nouvelle demande
        if created:
            cache.delete('service_requests_stats')
        else:
            # Vérifier si le statut a changé
            try:
                old_instance = ServiceRequest.objects.get(pk=instance.pk)
                if old_instance.status != instance.status:
                    # Déclencher la notification de changement de statut
                    notify_status_change.delay(instance.id, old_instance.status)
                    logger.info(
                        f"Changement de statut détecté - ID: {instance.id}, "
                        f"Client: {instance.client.email}, "
                        f"Service: {instance.service.name}, "
                        f"Ancien statut: {old_instance.status}, "
                        f"Nouveau statut: {instance.status}"
                    )
            except ServiceRequest.DoesNotExist:
                pass
            
        logger.info(
            f"{'Nouvelle' if created else 'Mise à jour'} demande de service - "
            f"ID: {instance.id}, Client: {instance.client.email}, "
            f"Service: {instance.service.name}, Status: {instance.status}"
        )
    except Exception as e:
        logger.error(f"Erreur dans le signal handle_service_request_update: {str(e)}")

@receiver(pre_save, sender=Service)
def handle_service_status_change(sender, instance, **kwargs):
    """
    Signal pour gérer les changements de statut des services
    """
    try:
        if instance.pk:  # Si ce n'est pas une nouvelle instance
            try:
                old_instance = Service.objects.get(pk=instance.pk)
                if old_instance.is_active != instance.is_active:
                    # Invalider le cache des services
                    cache.delete('active_services')
                    logger.info(
                        f"Statut du service modifié - ID: {instance.id}, "
                        f"Nom: {instance.name}, "
                        f"Nouveau statut: {'actif' if instance.is_active else 'inactif'}"
                    )
            except Service.DoesNotExist:
                pass
    except Exception as e:
        logger.error(f"Erreur dans le signal handle_service_status_change: {str(e)}") 