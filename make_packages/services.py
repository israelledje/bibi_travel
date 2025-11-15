from django.core.exceptions import ValidationError
from django.db import transaction
from django.core.files.storage import default_storage
from .models import TravelPackage
import logging
from functools import wraps
from django.utils import timezone
from decimal import Decimal
from PIL import Image

logger = logging.getLogger(__name__)

def log_action(action_type):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = timezone.now()
            try:
                result = func(*args, **kwargs)
                end_time = timezone.now()
                duration = (end_time - start_time).total_seconds()
                logger.info(
                    f"{action_type} réussi - Durée: {duration}s",
                    extra={
                        'action': action_type,
                        'status': 'success',
                        'duration': duration,
                        'user': kwargs.get('user', 'Anonymous')
                    }
                )
                return result
            except Exception as e:
                logger.error(
                    f"{action_type} échoué - Erreur: {str(e)}",
                    exc_info=True,
                    extra={
                        'action': action_type,
                        'status': 'error',
                        'error_type': type(e).__name__,
                        'user': kwargs.get('user', 'Anonymous')
                    }
                )
                raise
        return wrapper
    return decorator

class PackageService:
    @staticmethod
    @log_action("Création package")
    @transaction.atomic
    def create_package(form, user):
        try:
            with transaction.atomic():
                package = form.save()  # Retiré commit=False car on veut sauvegarder directement
                logger.info(f"Package créé avec succès: {package.title} par {user.username}")
                return package
        except Exception as e:
            logger.error(f"Erreur lors de la création du package: {str(e)}")
            raise ValidationError("Erreur lors de la création du package")

    @staticmethod
    @log_action("Mise à jour package")
    @transaction.atomic
    def update_package(package, form, user):
        try:
            # Sauvegarder le formulaire sans commit
            updated_package = form.save(commit=False)
            # Mettre à jour les champs supplémentaires si nécessaire
            updated_package.save()
            # Sauvegarder les relations many-to-many
            form.save_m2m()
            logger.info(f"Package mis à jour: {updated_package.title} par {user.username}")
            return updated_package
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour du package: {str(e)}")
            raise ValidationError(f"Erreur lors de la mise à jour du package: {str(e)}")

    @staticmethod
    @log_action("Suppression package")
    def delete_package(package, user):
        try:
            title = package.title
            if package.image:
                default_storage.delete(package.image.path)
            package.delete()
            logger.info(f"Package supprimé: {title} par {user.username}")
        except Exception as e:
            logger.error(f"Erreur lors de la suppression du package: {str(e)}")
            raise ValidationError("Erreur lors de la suppression du package")

    @staticmethod
    def validate_dates(validity_start, validity_end):
        if validity_start and validity_end:
            if validity_start >= validity_end:
                raise ValidationError("La date de début doit être antérieure à la date de fin")
            
            today = timezone.now().date()
            if validity_start < today:
                raise ValidationError("La date de début ne peut pas être dans le passé")

    @staticmethod
    def validate_promotion(price, promotion_price, has_promotion):
        if has_promotion:
            if not promotion_price:
                raise ValidationError("Le prix promotionnel est requis lorsqu'une promotion est active.")
            if promotion_price >= price:
                raise ValidationError("Le prix promotionnel doit être inférieur au prix normal")
            # Vérifier que la réduction est d'au moins 5%
            min_discount = price * Decimal('0.05')
            if (price - promotion_price) < min_discount:
                raise ValidationError("La réduction doit être d'au moins 5%")

    @staticmethod
    def validate_image(image):
        try:
            img = Image.open(image)
            # Vérifier la taille maximale (ex: 5MB)
            if image.size > 5 * 1024 * 1024:
                raise ValidationError("L'image ne doit pas dépasser 5MB")
            # Vérifier les dimensions
            if img.width > 2000 or img.height > 2000:
                raise ValidationError("Les dimensions de l'image sont trop grandes")
        except Exception as e:
            raise ValidationError(f"Image invalide: {str(e)}")
