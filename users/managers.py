from django.contrib.auth.base_user import BaseUserManager
from django.utils.translation import gettext_lazy as _
import logging

logger = logging.getLogger(__name__)

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password, **extra_fields):
        """
        Crée et sauvegarde un utilisateur avec l'email et le mot de passe donnés.
        """
        if not email:
            raise ValueError(_('L\'adresse e-mail doit être définie'))
        email = self.normalize_email(email)
        
        # Définir is_active=True par défaut pour les nouveaux utilisateurs
        extra_fields.setdefault('is_active', True)
        
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        
        try:
            user.save(using=self._db)
            logger.info(f"Nouvel utilisateur créé avec l'email: {email}")
        except Exception as e:
            logger.error(f"Erreur lors de la création de l'utilisateur: {str(e)}")
            raise
            
        return user

    def create_superuser(self, email, password, **extra_fields):
        """
        Crée et sauvegarde un superutilisateur avec l'email et le mot de passe donnés.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Le superutilisateur doit avoir is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Le superutilisateur doit avoir is_superuser=True.'))
            
        try:
            user = self.create_user(email, password, **extra_fields)
            logger.info(f"Nouveau superutilisateur créé avec l'email: {email}")
            return user
        except Exception as e:
            logger.error(f"Erreur lors de la création du superutilisateur: {str(e)}")
            raise
