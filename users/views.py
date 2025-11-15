from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import login as auth_login
from django.http import JsonResponse
from .models import CustomUser
from .forms import CustomUserCreationForm, CustomUserChangeForm
import logging
from django.utils.translation import gettext as _
from django.core.exceptions import PermissionDenied
from django.templatetags.static import static  # Ajoutez cette ligne en haut du fichier
import os
from django.conf import settings

logger = logging.getLogger(__name__)

# Create your views here.

def activate_account(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid)
        logger.info(f"Tentative d'activation du compte pour l'utilisateur ID: {uid}")
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None
        logger.error(f"Échec de l'activation du compte : utilisateur non trouvé pour UID: {uidb64}")

    if user is not None and default_token_generator.check_token(user, token):
        user.is_active = True
        user.email_confirmed = True
        user.save()
        login(request, user)
        logger.info(f"Compte activé avec succès pour l'utilisateur : {user.email} (ID: {user.id})")
        messages.success(request, _('Votre compte a été activé avec succès !'))
        return redirect('home')
    else:
        logger.warning(f"Tentative d'activation de compte invalide pour UID: {uidb64}")
        return render(request, 'users/activation_invalid.html')

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            logger.info(f"Nouvel utilisateur enregistré : {user.email} (ID: {user.id})")
            messages.success(request, _('Votre compte a été créé avec succès !'))
            next_url = request.POST.get('next') or 'home'
            return redirect(next_url)
        else:
            logger.warning(f"Échec de l'enregistrement d'un nouvel utilisateur : {form.errors}")
    else:
        form = CustomUserCreationForm()
    return render(request, 'users/register.html', {'form': form, 'next': request.GET.get('next', '')})

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        logger.info(f"Tentative de connexion pour l'email: {email}")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            auth_login(request, user)
            logger.info(f"Utilisateur connecté : {user.email} (ID: {user.id})")
            messages.success(request, _('Vous êtes maintenant connecté.'))
            next_url = request.POST.get('next') or 'home'
            return redirect(next_url)
        else:
            logger.warning(f"Échec de la connexion pour l'email: {email}")
            messages.error(request, _("Adresse e-mail ou mot de passe incorrect."))
    return render(request, 'users/login.html', {'next': request.GET.get('next', '')})

@login_required
def profile(request):
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            user = form.save()
            
            # Si la requête est AJAX et contient une image
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and 'profile_picture' in request.FILES:
                return JsonResponse({
                    'status': 'success',
                    'message': _('Photo de profil mise à jour avec succès'),
                    'profile_picture_url': user.get_profile_picture_url()
                })
            
            # Journalisation des modifications
            logger.info(f"Profil mis à jour pour l'utilisateur : {user.email} (ID: {user.id})")
            
            # Si la requête est AJAX, renvoyer une réponse JSON
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'success',
                    'message': _('Profil mis à jour avec succès'),
                    'user': {
                        'email': user.email,
                        'full_name': user.get_full_name(),
                        'ville_display': dict(user.Ville.choices).get(user.ville, ''),
                        'pays_display': dict(user.Pays.choices).get(user.pays, ''),
                        'profile_picture_url': user.get_profile_picture_url()
                    }
                })
            
            messages.success(request, _('Votre profil a été mis à jour avec succès !'))
            return redirect('users:profile')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'error',
                    'errors': form.errors
                }, status=400)
            
            messages.error(request, _('Erreur lors de la mise à jour du profil. Veuillez vérifier les informations saisies.'))
    else:
        form = CustomUserChangeForm(instance=request.user)
    
    context = {
        'form': form,
        'is_admin': is_admin(request.user)
    }
    return render(request, 'users/profile.html', context)

@login_required
def logout_view(request):
    logger.info(f"Déconnexion de l'utilisateur : {request.user.email} (ID: {request.user.id})")
    logout(request)
    messages.info(request, _('Vous avez été déconnecté avec succès.'))
    return redirect('home')

def is_admin(user):
    return user.groups.filter(name='Administrateurs').exists()

def admin_required(view_func):
    decorated_view_func = user_passes_test(is_admin, login_url='home')(view_func)
    return decorated_view_func

@login_required
def select_avatar(request):
    # Accepter les requêtes POST avec ou sans header X-Requested-With
    # pour éviter les problèmes de redirection
    if request.method == 'POST':
        avatar_name = request.POST.get('avatar_name')
        if avatar_name:
            try:
                # Construire le chemin de l'avatar
                avatar_path = f'images/avatars/{avatar_name}'
                
                # Chercher dans tous les dossiers STATICFILES_DIRS
                static_path = None
                for static_dir in settings.STATICFILES_DIRS:
                    potential_path = os.path.join(static_dir, avatar_path)
                    if os.path.exists(potential_path):
                        static_path = potential_path
                        break
                
                # Si pas trouvé dans STATICFILES_DIRS, essayer dans STATIC_ROOT
                if not static_path:
                    static_root_path = os.path.join(settings.STATIC_ROOT, avatar_path)
                    if os.path.exists(static_root_path):
                        static_path = static_root_path
                
                # Vérifier si l'avatar existe
                if not static_path or not os.path.exists(static_path):
                    logger.error(f"Avatar non trouvé: {avatar_name}. Cherché dans: {settings.STATICFILES_DIRS}")
                    return JsonResponse({
                        'status': 'error',
                        'message': _('Avatar non trouvé')
                    }, status=404)
                
                # Copier l'avatar vers le dossier media
                media_path = os.path.join(settings.MEDIA_ROOT, 'profile_pics', avatar_name)
                os.makedirs(os.path.dirname(media_path), exist_ok=True)
                import shutil
                shutil.copy2(static_path, media_path)
                
                # Mettre à jour le profil de l'utilisateur
                request.user.profile_picture = f'profile_pics/{avatar_name}'
                request.user.save()
                
                return JsonResponse({
                    'status': 'success',
                    'message': _('Avatar mis à jour avec succès'),
                    'avatar_url': request.user.get_profile_picture_url()
                })
            except Exception as e:
                logger.error(f"Erreur lors de la sélection de l'avatar: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
                return JsonResponse({
                    'status': 'error',
                    'message': _('Une erreur est survenue lors de la mise à jour de l\'avatar')
                }, status=500)
    
    # Si c'est une requête GET, retourner une erreur JSON
    if request.method == 'GET':
        return JsonResponse({
            'status': 'error',
            'message': _('Cette URL nécessite une requête POST')
        }, status=405)  # Method Not Allowed
    
    # Si c'est POST mais sans avatar_name
    if request.method == 'POST' and not request.POST.get('avatar_name'):
        return JsonResponse({
            'status': 'error',
            'message': _('Le nom de l\'avatar est requis')
        }, status=400)
    
    # Pour toute autre méthode (OPTIONS, etc.)
    return JsonResponse({
        'status': 'error',
        'message': _('Méthode non autorisée')
    }, status=405)
