from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.contrib.auth import get_user_model
from django.utils.html import strip_tags
from datetime import timedelta
from django.utils import timezone
import logging

User = get_user_model()
logger = logging.getLogger(__name__)

def send_client_notification(service_request):
    """Envoie une notification par email au client"""
    context = {
        'service_request': service_request,
        'status': service_request.get_status_display()
    }
    
    client_html = render_to_string('b_services/emails/client_notification.html', context)
    send_mail(
        subject=f'Confirmation de votre demande - {service_request.service.name}',
        message=strip_tags(client_html),
        html_message=client_html,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[service_request.client.email]
    )

def send_staff_notification(service_request):
    """Envoie une notification par email au staff"""
    context = {
        'service_request': service_request,
        'status': service_request.get_status_display()
    }
    
    admin_html = render_to_string('b_services/emails/admin_notification.html', context)
    admin_users = User.objects.filter(is_staff=True, is_active=True)
    
    for admin in admin_users:
        send_mail(
            subject=f'Nouvelle demande de service - {service_request.service.name}',
            message=strip_tags(admin_html),
            html_message=admin_html,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin.email]
        )

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def notify_new_service_request(self, request_id):
    """Envoie des notifications pour une nouvelle demande de service avec gestion des erreurs"""
    from .models import ServiceRequest
    
    try:
        service_request = ServiceRequest.objects.select_related(
            'client', 
            'service'
        ).get(id=request_id)
        
        # Notification au client avec retry en cas d'échec
        try:
            send_client_notification(service_request)
        except Exception as exc:
            logger.error(f"Erreur lors de l'envoi de la notification client: {str(exc)}")
            raise self.retry(exc=exc)
            
        # Notification au staff avec retry en cas d'échec
        try:
            send_staff_notification(service_request)
        except Exception as exc:
            logger.error(f"Erreur lors de l'envoi de la notification staff: {str(exc)}")
            raise self.retry(exc=exc)
            
        return True
        
    except ServiceRequest.DoesNotExist:
        logger.error(f"ServiceRequest {request_id} non trouvée")
        return False
    except Exception as e:
        logger.error(f"Erreur lors de l'envoi des notifications: {str(e)}")
        raise self.retry(exc=e)

@shared_task(bind=True, max_retries=3)
def notify_status_change(self, request_id, old_status):
    """Envoie des notifications lors d'un changement de statut"""
    from .models import ServiceRequest
    
    try:
        service_request = ServiceRequest.objects.select_related('client', 'service').get(id=request_id)
        
        context = {
            'service_request': service_request,
            'old_status': old_status,
            'new_status': service_request.get_status_display()
        }
        
        # Notification au client
        try:
            client_html = render_to_string('b_services/emails/status_update.html', context)
            send_mail(
                subject=f'Mise à jour de votre demande - {service_request.service.name}',
                message=strip_tags(client_html),
                html_message=client_html,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[service_request.client.email]
            )
        except Exception as exc:
            logger.error(f"Erreur lors de l'envoi de la notification de changement de statut: {str(exc)}")
            raise self.retry(exc=exc)
        
        return True
        
    except ServiceRequest.DoesNotExist:
        logger.error(f"ServiceRequest {request_id} non trouvée")
        return False
    except Exception as e:
        logger.error(f"Erreur inattendue: {str(e)}")
        raise self.retry(exc=e)

@shared_task
def send_reminder_for_pending_requests():
    """Envoie des rappels pour les demandes en attente depuis plus de 48h"""
    from .models import ServiceRequest
    
    try:
        pending_requests = ServiceRequest.objects.filter(
            status='pending',
            created_at__lte=timezone.now() - timedelta(hours=48)
        ).select_related('client', 'service')

        for request in pending_requests:
            context = {
                'service_request': request,
                'hours_waiting': 48
            }
            
            # Notification au staff
            staff_html = render_to_string('b_services/emails/staff_reminder.html', context)
            send_mail(
                subject=f'Rappel : Demande en attente - {request.service.name}',
                message=strip_tags(staff_html),
                html_message=staff_html,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[admin[1] for admin in settings.ADMINS]
            )
            
        return True
        
    except Exception as e:
        logger.error(f"Erreur lors de l'envoi des rappels: {str(e)}")
        return False