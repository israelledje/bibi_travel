import logging
from django.http import JsonResponse

logger = logging.getLogger(__name__)

class PackageErrorMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            response = self.get_response(request)
            return response
        except Exception as e:
            logger.error(f"Erreur: {str(e)}")
            return JsonResponse({
                'error': 'Une erreur est survenue',
                'detail': str(e)
            }, status=500) 