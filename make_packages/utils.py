from django.contrib import messages
import logging
from functools import wraps
from time import time
from django.utils import timezone
import qrcode
import base64
from io import BytesIO
from django.template.loader import render_to_string
from weasyprint import HTML
from django.conf import settings
import os
from django.contrib.staticfiles import finders

logger = logging.getLogger(__name__)

class MessageMixin:
    success_message = None
    error_message = None

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.success_message:
            messages.success(self.request, self.success_message)
        return response

    def form_invalid(self, form):
        response = super().form_invalid(form)
        if self.error_message:
            messages.error(self.request, self.error_message)
        return response

def log_action(action_type):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time()
            request_id = kwargs.get('request_id', 'N/A')
            user = getattr(args[0], 'request', None)
            if user:
                user = user.user.username
            else:
                user = kwargs.get('user', 'Anonymous')

            logger.info(f"[{request_id}] Début de l'action {action_type} par {user}")
            
            try:
                result = func(*args, **kwargs)
                execution_time = time() - start_time
                
                logger.info(
                    f"[{request_id}] Fin de l'action {action_type} - Durée: {execution_time:.2f}s",
                    extra={
                        'request_id': request_id,
                        'action': action_type,
                        'status': 'success',
                        'duration': execution_time,
                        'user': user,
                        'timestamp': timezone.now().isoformat()
                    }
                )
                return result
                
            except Exception as e:
                execution_time = time() - start_time
                logger.error(
                    f"[{request_id}] Échec de l'action {action_type} - Erreur: {str(e)}",
                    exc_info=True,
                    extra={
                        'request_id': request_id,
                        'action': action_type,
                        'status': 'error',
                        'error_type': type(e).__name__,
                        'duration': execution_time,
                        'user': user,
                        'timestamp': timezone.now().isoformat()
                    }
                )
                raise
                
        return wrapper
    return decorator

class ErrorLoggingMixin:
    def handle_error(self, error, context=None):
        """
        Gère et log les erreurs de manière centralisée
        """
        context = context or {}
        error_id = str(timezone.now().timestamp())
        
        logger.error(
            f"Error ID: {error_id} - {str(error)}",
            exc_info=True,
            extra={
                'error_id': error_id,
                'view': self.__class__.__name__,
                'user': getattr(self.request, 'user', None),
                'context': context
            }
        )
        
        return error_id

def generate_booking_invoice_pdf(booking):
    """
    Génère un PDF professionnel pour une facture de réservation
    """
    # Trouver le chemin absolu du logo
    logo_path = finders.find('images/logo.jpg')
    if not logo_path:
        logo_path = os.path.join(settings.STATIC_ROOT, 'images/logo.jpg')
    
    # Convertir le logo en base64
    logo_base64 = None
    if os.path.exists(logo_path):
        with open(logo_path, 'rb') as f:
            logo_base64 = base64.b64encode(f.read()).decode()

    # Générer le QR code avec les informations de la réservation
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    
    # Inclure les informations importantes dans le QR code
    qr_data = {
        'id': booking.id,
        'package': booking.package.title,
        'date': booking.booking_date.strftime('%Y-%m-%d'),
        'ref': f"BTR-BKG-{booking.id:06d}"
    }
    qr.add_data(str(qr_data))
    qr.make(fit=True)
    qr_image = qr.make_image(fill_color="black", back_color="white")
    
    # Convertir le QR code en base64 pour l'inclure dans le HTML
    buffered = BytesIO()
    qr_image.save(buffered, format='PNG')
    qr_code = base64.b64encode(buffered.getvalue()).decode()

    # Préparer le contexte pour le template
    context = {
        'booking': booking,
        'package': booking.package,
        'user': booking.user,
        'now': timezone.now(),
        'qr_code': qr_code,
        'logo_base64': logo_base64,
        'company_info': {
            'name': 'BIBI TRAVELS',
            'address': 'Rond Point Nlongkak',
            'city': 'Yaoundé',
            'country': 'Cameroun',
            'phone': '+237 694 82 78 81',
            'email': 'info@bibitravels.net',
            'rccm': 'RC/YAE/B/2024/0000',
            'tva': 'CM12345678900'
        }
    }

    # Générer le HTML
    html_string = render_to_string('make_packages/pdf/booking_invoice_pdf.html', context)
    
    # Créer le PDF avec WeasyPrint
    pdf_file = BytesIO()
    try:
        HTML(string=html_string, base_url=settings.STATIC_ROOT).write_pdf(
            pdf_file,
            stylesheets=[
                os.path.join(settings.STATIC_ROOT, 'css/pdf.css')
            ] if os.path.exists(os.path.join(settings.STATIC_ROOT, 'css/pdf.css')) else [],
            presentational_hints=True
        )
    except Exception as e:
        logger.error(f"Erreur lors de la génération du PDF: {str(e)}")
        # Essayer sans stylesheet si le fichier CSS n'existe pas
        HTML(string=html_string, base_url=settings.STATIC_ROOT).write_pdf(
            pdf_file,
            presentational_hints=True
        )
    
    # Remettre le curseur au début du fichier
    pdf_file.seek(0)
    return pdf_file
