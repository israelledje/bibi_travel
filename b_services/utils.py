import qrcode
import base64
from io import BytesIO
from django.template.loader import render_to_string
from django.utils import timezone
from weasyprint import HTML
from django.conf import settings
import os
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.contrib.staticfiles import finders

def generate_service_request_pdf(service_request):
    """
    Génère un PDF professionnel pour une demande de service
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

    # Générer le QR code avec les informations de la demande
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    
    # Inclure les informations importantes dans le QR code
    qr_data = {
        'id': service_request.id,
        'service': service_request.service.name,
        'date': service_request.created_at.strftime('%Y-%m-%d'),
        'ref': f"BTR-{service_request.id:06d}"
    }
    qr.add_data(str(qr_data))
    qr.make(fit=True)
    qr_image = qr.make_image(fill_color="black", back_color="white")
    
    # Convertir le QR code en base64 pour l'inclure dans le HTML
    buffered = BytesIO()
    qr_image.save(buffered)
    qr_code = base64.b64encode(buffered.getvalue()).decode()

    # Préparer le contexte pour le template
    context = {
        'request': service_request,
        'now': timezone.now(),
        'qr_code': qr_code,
        'logo_base64': logo_base64,
        'company_info': {
            'name': 'BibiTravels',
            'address': 'Rond Point Nlongkak',
            'city': 'Yaoundé',
            'country': 'Cameroun',
            'phone': '+237 694 82 78 81',
            'email': 'contact@bibitravels.com',
            'rccm': 'RC/YAE/B/2024/0000',
            'tva': 'CM12345678900'
        }
    }

    # Générer le HTML
    html_string = render_to_string('b_services/pdf/service_request_pdf.html', context)
    
    # Créer le PDF avec WeasyPrint
    pdf_file = BytesIO()
    HTML(string=html_string, base_url=settings.STATIC_ROOT).write_pdf(
        pdf_file,
        stylesheets=[
            os.path.join(settings.STATIC_ROOT, 'css/pdf.css')
        ],
        presentational_hints=True
    )
    
    # Remettre le curseur au début du fichier
    pdf_file.seek(0)
    return pdf_file

def send_notification(user_id, notification_data):
    """
    Envoie une notification à un utilisateur spécifique via WebSocket
    
    Args:
        user_id (int): ID de l'utilisateur
        notification_data (dict): Données de la notification contenant:
            - title: Titre de la notification
            - message: Message de la notification
            - type: Type de notification (success, warning, danger, etc.)
    """
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"user_{user_id}_notifications",
        {
            "type": "notify_service_update",
            "data": notification_data
        }
    ) 