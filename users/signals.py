from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.contrib.auth.models import Group
from .models import CustomUser
import logging
import os

logger = logging.getLogger(__name__)

@receiver(post_save, sender=CustomUser)
def assign_default_group(sender, instance, created, **kwargs):
    if created:
        try:
            if instance.is_superuser:
                admin_group, _ = Group.objects.get_or_create(name='Administrateurs')
                instance.groups.add(admin_group)
            else:
                client_group, _ = Group.objects.get_or_create(name='Clients')
                instance.groups.add(client_group)
            logger.info(f"Groupe assigné avec succès pour l'utilisateur {instance.email}")
        except Exception as e:
            logger.error(f"Erreur lors de l'assignation du groupe pour {instance.email}: {str(e)}")

@receiver(post_delete, sender=CustomUser)
def auto_delete_profile_picture_on_delete(sender, instance, **kwargs):
    """
    Supprime le fichier image lorsque l'utilisateur est supprimé
    """
    if instance.profile_picture:
        if os.path.isfile(instance.profile_picture.path):
            os.remove(instance.profile_picture.path)

@receiver(pre_save, sender=CustomUser)
def auto_delete_profile_picture_on_change(sender, instance, **kwargs):
    """
    Supprime l'ancienne image si elle est modifiée
    """
    if not instance.pk:
        return False

    try:
        old_profile = CustomUser.objects.get(pk=instance.pk).profile_picture
        new_profile = instance.profile_picture
        if old_profile and old_profile != new_profile:
            if os.path.isfile(old_profile.path):
                os.remove(old_profile.path)
    except CustomUser.DoesNotExist:
        return False
