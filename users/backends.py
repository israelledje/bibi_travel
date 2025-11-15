from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q
import logging

logger = logging.getLogger(__name__)

class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        try:
            user = UserModel.objects.get(Q(email__iexact=username))
            logger.info(f"Tentative d'authentification pour l'utilisateur: {username}")
            if user.check_password(password) and self.user_can_authenticate(user):
                logger.info(f"Authentification réussie pour l'utilisateur: {username}")
                return user
            else:
                logger.warning(f"Échec de l'authentification pour l'utilisateur: {username}")
        except UserModel.DoesNotExist:
            logger.warning(f"Utilisateur non trouvé: {username}")
        return None
