"""
Middleware pour tracker les visiteurs et leurs pages visitées
"""
import re
import logging
from django.utils import timezone
from django.db import transaction
from .models import Visitor, PageView

logger = logging.getLogger(__name__)

# Liste des bots connus
BOT_USER_AGENTS = [
    'bot', 'crawler', 'spider', 'scraper', 'facebookexternalhit',
    'twitterbot', 'rogerbot', 'linkedinbot', 'embedly', 'quora',
    'pinterest', 'slackbot', 'redditbot', 'applebot', 'whatsapp',
    'flipboard', 'tumblr', 'bitlybot', 'skypeuripreview', 'nuzzel',
    'discordbot', 'googlebot', 'yandexbot', 'bingbot', 'baiduspider'
]


def get_client_ip(request):
    """Récupère l'adresse IP réelle du client"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def parse_user_agent(user_agent_string):
    """Parse le user agent pour extraire les informations"""
    if not user_agent_string:
        return {}
    
    info = {
        'browser': 'Unknown',
        'os': 'Unknown',
        'device_type': 'desktop'
    }
    
    user_agent_lower = user_agent_string.lower()
    
    # Détecter le type d'appareil
    if any(mobile in user_agent_lower for mobile in ['mobile', 'android', 'iphone', 'ipod']):
        info['device_type'] = 'mobile'
    elif 'tablet' in user_agent_lower or 'ipad' in user_agent_lower:
        info['device_type'] = 'tablet'
    
    # Détecter le navigateur
    if 'chrome' in user_agent_lower and 'edg' not in user_agent_lower:
        info['browser'] = 'Chrome'
    elif 'firefox' in user_agent_lower:
        info['browser'] = 'Firefox'
    elif 'safari' in user_agent_lower and 'chrome' not in user_agent_lower:
        info['browser'] = 'Safari'
    elif 'edg' in user_agent_lower:
        info['browser'] = 'Edge'
    elif 'opera' in user_agent_lower or 'opr' in user_agent_lower:
        info['browser'] = 'Opera'
    
    # Détecter l'OS
    if 'windows' in user_agent_lower:
        info['os'] = 'Windows'
    elif 'mac' in user_agent_lower or 'macintosh' in user_agent_lower:
        info['os'] = 'macOS'
    elif 'linux' in user_agent_lower:
        info['os'] = 'Linux'
    elif 'android' in user_agent_lower:
        info['os'] = 'Android'
    elif 'ios' in user_agent_lower or 'iphone' in user_agent_lower or 'ipad' in user_agent_lower:
        info['os'] = 'iOS'
    
    return info


def is_bot(user_agent_string):
    """Vérifie si le user agent est un bot"""
    if not user_agent_string:
        return False
    user_agent_lower = user_agent_string.lower()
    return any(bot in user_agent_lower for bot in BOT_USER_AGENTS)


def get_geo_info(ip_address):
    """
    Récupère les informations géographiques depuis l'IP
    Note: Pour une production réelle, utilisez une API comme ipapi.co, ip-api.com, etc.
    """
    # Pour l'instant, on retourne des valeurs vides
    # Vous pouvez intégrer une API de géolocalisation ici
    return {
        'country': '',
        'city': '',
        'region': '',
        'timezone': '',
        'isp': ''
    }


class VisitorTrackingMiddleware:
    """
    Middleware pour tracker les visiteurs et leurs pages visitées
    """
    
    # URLs à exclure du tracking
    EXCLUDED_PATHS = [
        '/static/',
        '/media/',
        '/admin/jsi18n/',
        '/favicon.ico',
        '/robots.txt',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Ignorer certaines requêtes
        if self._should_skip_tracking(request):
            return self.get_response(request)
        
        # Récupérer l'IP
        ip_address = get_client_ip(request)
        
        # Vérifier si c'est un bot
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        if is_bot(user_agent):
            return self.get_response(request)
        
        # Tracker la visite
        try:
            with transaction.atomic():
                visitor = self._get_or_create_visitor(request, ip_address, user_agent)
                self._track_page_view(request, visitor)
        except Exception as e:
            logger.error(f"Erreur lors du tracking: {str(e)}", exc_info=True)
        
        response = self.get_response(request)
        return response
    
    def _should_skip_tracking(self, request):
        """Vérifie si on doit ignorer cette requête"""
        path = request.path
        
        # Ignorer les fichiers statiques et certaines URLs
        if any(path.startswith(excluded) for excluded in self.EXCLUDED_PATHS):
            return True
        
        # Ignorer les requêtes AJAX pour les pages vues (on track seulement les vraies pages)
        if request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest':
            return True
        
        return False
    
    def _get_or_create_visitor(self, request, ip_address, user_agent):
        """Récupère ou crée un visiteur"""
        session_key = request.session.session_key
        
        # Parser le user agent
        ua_info = parse_user_agent(user_agent)
        
        # Récupérer les infos géographiques (simplifié pour l'instant)
        geo_info = get_geo_info(ip_address)
        
        # Récupérer la langue
        language = request.LANGUAGE_CODE if hasattr(request, 'LANGUAGE_CODE') else request.META.get('HTTP_ACCEPT_LANGUAGE', '')[:5]
        
        # Récupérer le référent
        referrer = request.META.get('HTTP_REFERER', '')
        
        # Chercher un visiteur existant par session ou IP
        visitor = None
        if session_key:
            visitor = Visitor.objects.filter(session_key=session_key).first()
        
        if not visitor:
            visitor = Visitor.objects.filter(ip_address=ip_address).order_by('-last_visit').first()
            # Si le visiteur existe mais la session est différente, créer une nouvelle entrée
            if visitor and visitor.session_key != session_key:
                visitor = None
        
        if visitor:
            # Mettre à jour le visiteur existant
            visitor.last_visit = timezone.now()
            visitor.visit_count += 1
            visitor.user_agent = user_agent[:500]  # Limiter la taille
            visitor.browser = ua_info.get('browser', '')
            visitor.os = ua_info.get('os', '')
            visitor.device_type = ua_info.get('device_type', 'desktop')
            visitor.language = language
            if referrer:
                visitor.referrer = referrer[:200]
            if session_key:
                visitor.session_key = session_key
            if request.user.is_authenticated:
                visitor.user = request.user
            visitor.save()
        else:
            # Créer un nouveau visiteur
            visitor = Visitor.objects.create(
                ip_address=ip_address,
                user_agent=user_agent[:500],
                country=geo_info.get('country', ''),
                city=geo_info.get('city', ''),
                region=geo_info.get('region', ''),
                timezone=geo_info.get('timezone', ''),
                isp=geo_info.get('isp', ''),
                device_type=ua_info.get('device_type', 'desktop'),
                browser=ua_info.get('browser', ''),
                os=ua_info.get('os', ''),
                language=language,
                referrer=referrer[:200] if referrer else '',
                user=request.user if request.user.is_authenticated else None,
                session_key=session_key or '',
                is_bot=False
            )
        
        return visitor
    
    def _track_page_view(self, request, visitor):
        """Track une vue de page"""
        url = request.build_absolute_uri()
        path = request.path
        method = request.method
        referrer = request.META.get('HTTP_REFERER', '')
        
        PageView.objects.create(
            visitor=visitor,
            url=url[:500],
            path=path[:500],
            method=method,
            referrer=referrer[:500] if referrer else '',
            status_code=200  # Sera mis à jour après la réponse si nécessaire
        )

