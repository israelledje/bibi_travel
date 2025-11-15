from celery import shared_task
from celery.exceptions import CeleryError
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
import logging
from kombu.exceptions import OperationalError

logger = logging.getLogger(__name__)

def _execute_task(task, *args, **kwargs):
    """
    Essaie d'exécuter une tâche en asynchrone, avec repli synchrone si le broker n'est pas disponible.
    Retourne l'objet AsyncResult ou le résultat direct de la tâche lorsqu'elle est exécutée en mode eager.
    """
    eager = getattr(settings, 'CELERY_TASK_ALWAYS_EAGER', False)

    if eager:
        logger.debug(f"Exécution eager de la tâche {task.name}")
        return task.apply(args=args, kwargs=kwargs, throw=True)

    try:
        return task.delay(*args, **kwargs)
    except (OperationalError, CeleryError, ConnectionError) as exc:
        logger.warning(
            f"Impossible de planifier la tâche {task.name} via Celery ({exc}). "
            "Exécution synchrone en cours."
        )
        return task.apply(args=args, kwargs=kwargs, throw=True)


@shared_task(bind=True, max_retries=3)
def send_booking_confirmation(self, booking_id):
    """Envoie un email de confirmation de réservation de manière asynchrone"""
    from .models import PackageBooking
    
    logger.info(f"Début de l'envoi de l'email de confirmation pour la réservation {booking_id}")
    try:
        booking = PackageBooking.objects.get(id=booking_id)
        logger.info(f"Réservation trouvée : {booking}")
        
        context = {
            'booking': booking,
            'package': booking.package,
            'user': booking.user,
            'site_url': settings.SITE_URL,
        }
        
        html_message = render_to_string('make_packages/emails/booking_confirmation.html', context)
        text_message = render_to_string('make_packages/emails/booking_confirmation.txt', context)
        
        logger.info(f"Tentative d'envoi d'email à {booking.user.email}")
        try:
            send_mail(
                subject=f'Confirmation de votre réservation - {booking.package.title}',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.user.email],
                html_message=html_message,
                fail_silently=False,
            )
            logger.info("Email envoyé avec succès")
            return True
        except Exception as email_error:
            logger.error(f"Erreur lors de l'envoi de l'email: {str(email_error)}")
            if self.request.retries < self.max_retries:
                logger.info(f"Tentative de renvoi {self.request.retries + 1}/{self.max_retries}")
                raise self.retry(exc=email_error, countdown=60*5)
            raise
            
    except PackageBooking.DoesNotExist:
        logger.error(f"Réservation {booking_id} non trouvée")
        return False
    except Exception as e:
        logger.error(f"Erreur inattendue lors de l'envoi de l'email: {str(e)}")
        raise

@shared_task
def send_booking_status_update(booking_id, new_status):
    """Envoie un email de mise à jour du statut de la réservation"""
    from .models import PackageBooking
    
    try:
        booking = PackageBooking.objects.get(id=booking_id)
        
        context = {
            'booking': booking,
            'package': booking.package,
            'user': booking.user,
            'new_status': booking.get_status_display()
        }
        
        html_message = render_to_string('make_packages/emails/booking_status_update.html', context)
        text_message = render_to_string('make_packages/emails/booking_status_update.txt', context)
        
        send_mail(
            subject=f'Mise à jour de votre réservation - {booking.get_status_display()}',
            message=text_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        return True
        
    except Exception as e:
        logger.error(f"Erreur lors de l'envoi de l'email de mise à jour: {str(e)}")
        raise 


def queue_booking_confirmation(booking_id):
    """
    Interface commune pour planifier l'envoi de l'email de confirmation avec repli.
    """
    return _execute_task(send_booking_confirmation, booking_id)


def queue_booking_status_update(booking_id, new_status):
    """
    Interface commune pour planifier l'envoi de l'email de mise à jour avec repli.
    """
    return _execute_task(send_booking_status_update, booking_id, new_status)