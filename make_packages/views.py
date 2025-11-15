from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin, PermissionRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy, reverse
from django.contrib import messages
from django.shortcuts import get_object_or_404
from .models import TravelPackage, Service, PackageCategory, PackageBooking
from .forms import TravelPackageForm, ServiceForm, PackageBookingForm
from .services import PackageService
from .utils import MessageMixin
from django.core.exceptions import ValidationError
import logging
from django.db.models import Q, Count, F, DecimalField
from django.utils import timezone
from django.db.models.functions import Coalesce
from django.core.management import call_command
from django.http import HttpResponseRedirect, Http404, HttpResponse
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.views.decorators.csrf import csrf_protect
from django.utils.decorators import method_decorator
from .tasks import queue_booking_confirmation, queue_booking_status_update
from django.conf import settings
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff

class PackageListView(ListView):
    model = TravelPackage
    template_name = 'make_packages/package_list.html'
    context_object_name = 'packages'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset().select_related('category').prefetch_related('services', 'images')

        queryset = queryset.annotate(
            effective_price=Coalesce(
                'promotion_price',
                'price',
                output_field=DecimalField(max_digits=10, decimal_places=2)
            )
        )

        search_query = self.request.GET.get('q', '').strip()
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(destination__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(category__name__icontains=search_query)
            )

        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category_id=category)

        destination = self.request.GET.get('destination')
        if destination:
            queryset = queryset.filter(destination__iexact=destination)

        availability = self.request.GET.get('availability')
        if availability == 'available':
            queryset = queryset.filter(available=True)
        elif availability == 'featured':
            queryset = queryset.filter(featured=True)

        promotion = self.request.GET.get('promotion')
        if promotion == '1':
            queryset = queryset.filter(has_promotion=True)

        duration = self.request.GET.get('duration')
        if duration == 'short':
            queryset = queryset.filter(duration__lte=5)
        elif duration == 'medium':
            queryset = queryset.filter(duration__gte=6, duration__lte=9)
        elif duration == 'long':
            queryset = queryset.filter(duration__gte=10)

        sort = self.request.GET.get('sort')
        if sort == 'price_asc':
            queryset = queryset.order_by('effective_price', 'title')
        elif sort == 'price_desc':
            queryset = queryset.order_by('-effective_price', 'title')
        elif sort == 'newest':
            queryset = queryset.order_by('-created_at')
        elif sort == 'ending':
            queryset = queryset.order_by('validity_end')
        else:
            queryset = queryset.order_by('-featured', 'destination', 'effective_price')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        logger.debug("Préparation du contexte pour la liste des packages")
        base_queryset = TravelPackage.objects.filter(available=True)

        context['total_packages'] = TravelPackage.objects.count()
        context['available_packages'] = base_queryset.count()
        context['destinations'] = base_queryset.values_list('destination', flat=True).distinct().order_by('destination')
        context['categories'] = PackageCategory.objects.annotate(
            package_count=Count('travelpackage')
        ).filter(package_count__gt=0).order_by('name')
        context['current_sort'] = self.request.GET.get('sort', '')
        context['current_filters'] = {
            key: value for key, value in self.request.GET.items() if value and key in {
                'q', 'category', 'destination', 'availability', 'promotion', 'duration'
            }
        }
        context['has_active_filters'] = bool(context['current_filters'])
        context['promotion_count'] = base_queryset.filter(has_promotion=True).count()
        context['featured_count'] = base_queryset.filter(featured=True).count()
        return context

class PackageDetailView(DetailView):
    model = TravelPackage
    template_name = 'make_packages/package_detail.html'
    context_object_name = 'package'
    slug_url_kwarg = 'slug'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Ajout de print pour le débogage
        print(f"Package trouvé : {self.object.title}")
        context['user'] = self.request.user
        return context

@method_decorator(csrf_protect, name='dispatch')
class PackageCreateView(LoginRequiredMixin, StaffRequiredMixin, CreateView):
    model = TravelPackage
    form_class = TravelPackageForm
    template_name = 'make_packages/package_form.html'
    success_url = reverse_lazy('make_packages:package-list')  # Ajout du namespace

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm('make_packages.add_travelpackage'):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            PackageService.create_package(form, self.request.user)
            messages.success(self.request, "Package créé avec succès!")
            return super().form_valid(form)
        except ValidationError as e:
            messages.error(self.request, str(e))
            return super().form_invalid(form)

class PackageUpdateView(LoginRequiredMixin, UserPassesTestMixin, MessageMixin, UpdateView):
    model = TravelPackage
    form_class = TravelPackageForm
    template_name = 'make_packages/package_form.html'
    success_message = "Le package a été mis à jour avec succès."
    error_message = "Une erreur s'est produite lors de la mise à jour du package."

    def test_func(self):
        return self.request.user.is_staff

    def get_success_url(self):
        return reverse('make_packages:package-detail', kwargs={'slug': self.object.slug})

    def form_valid(self, form):
        logger.info(f"Tentative de mise à jour du package {self.get_object().pk} par l'utilisateur {self.request.user}")
        try:
            with transaction.atomic():
                package = form.save(commit=False)
                package.save()
                form.save_m2m()
                messages.success(self.request, self.success_message)
                return HttpResponseRedirect(self.get_success_url())
        except ValidationError as e:
            logger.error(f"Erreur de validation lors de la mise à jour du package {self.get_object().pk}: {str(e)}")
            messages.error(self.request, f"Erreur de validation: {str(e)}")
            return self.form_invalid(form)
        except Exception as e:
            logger.exception(f"Erreur inattendue lors de la mise à jour du package {self.get_object().pk}: {str(e)}")
            messages.error(self.request, "Une erreur inattendue s'est produite. L'administrateur a été notifié.")
            return self.form_invalid(form)

    def form_invalid(self, form):
        logger.warning(f"Formulaire invalide pour le package {self.get_object().pk}")
        logger.debug(f"Erreurs du formulaire: {form.errors}")
        messages.error(self.request, "Le formulaire contient des erreurs. Veuillez vérifier les champs.")
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        logger.debug(f"Préparation du contexte pour le package {self.get_object().pk}")
        return context

class PackageDeleteView(LoginRequiredMixin, StaffRequiredMixin, DeleteView):
    model = TravelPackage
    template_name = 'make_packages/package_confirm_delete.html'
    success_url = reverse_lazy('make_packages:package-list')  # Ajout du namespace

    def delete(self, request, *args, **kwargs):
        try:
            package = self.get_object()
            PackageService.delete_package(package, self.request.user)
            messages.success(request, "Package supprimé avec succès!")
            return super().delete(request, *args, **kwargs)
        except ValidationError as e:
            messages.error(request, str(e))
            return self.render_to_response(self.get_context_data())

class ServiceListView(LoginRequiredMixin, StaffRequiredMixin, ListView):
    model = Service
    template_name = 'make_packages/service_list.html'
    context_object_name = 'services'
    paginate_by = 10

class ServiceCreateView(LoginRequiredMixin, StaffRequiredMixin, CreateView):
    model = Service
    form_class = ServiceForm
    template_name = 'make_packages/service_form.html'
    success_url = reverse_lazy('make_packages:service-list')

    def form_valid(self, form):
        messages.success(self.request, "Service créé avec succès!")
        return super().form_valid(form)

class ServiceUpdateView(LoginRequiredMixin, StaffRequiredMixin, UpdateView):
    model = Service
    form_class = ServiceForm
    template_name = 'make_packages/service_form.html'
    success_url = reverse_lazy('make_packages:service-list')

    def form_valid(self, form):
        messages.success(self.request, "Service mis à jour avec succès!")
        return super().form_valid(form)

class ServiceDeleteView(LoginRequiredMixin, StaffRequiredMixin, DeleteView):
    model = Service
    template_name = 'make_packages/service_confirm_delete.html'
    success_url = reverse_lazy('make_packages:service-list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, "Service supprimé avec succès!")
        return super().delete(request, *args, **kwargs)

# Create your views here.

class PackageBookingCreateView(LoginRequiredMixin, CreateView):
    """
    Vue pour créer une nouvelle réservation de package.
    
    Attributes:
        model: Le modèle PackageBooking
        form_class: Le formulaire de réservation
        template_name: Le template à utiliser
        
    Methods:
        form_valid: Valide et traite le formulaire
        get_success_url: Retourne l'URL de redirection après succès
    """
    model = PackageBooking
    form_class = PackageBookingForm
    template_name = 'make_packages/booking_form.html'

    def get_success_url(self):
        return reverse_lazy('make_packages:booking-detail', kwargs={'pk': self.object.pk})

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        self.package = get_object_or_404(TravelPackage, slug=self.kwargs['slug'])
        kwargs['package'] = self.package
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['package'] = self.package
        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                # Sauvegarder la réservation
                form.instance.package = self.package
                form.instance.user = self.request.user
                form.instance.total_price = self.package.promotion_price if self.package.has_promotion else self.package.price
                form.instance.total_price *= form.cleaned_data['number_of_travelers']
                self.object = form.save()

                # Envoyer l'email de confirmation via la tâche Celery
                try:
                    queue_booking_confirmation(self.object.id)
                except Exception as e:
                    logger.error(f"Erreur lors de l'envoi de l'email de confirmation: {str(e)}")
                    messages.warning(
                        self.request,
                        "La réservation a été créée mais l'email de confirmation n'a pas pu être envoyé."
                    )

                messages.success(self.request, "Réservation créée avec succès!")
                return HttpResponseRedirect(self.get_success_url())

        except Exception as e:
            logger.error(f"Erreur lors de la création de la réservation: {str(e)}")
            messages.error(self.request, "Une erreur est survenue lors de la création de la réservation.")
            return self.form_invalid(form)

    def dispatch(self, request, *args, **kwargs):
        try:
            self.package = get_object_or_404(TravelPackage, slug=self.kwargs['slug'])
            if not self.package.is_bookable:
                messages.error(request, "Ce package n'est pas disponible à la réservation")
                return redirect('make_packages:package-detail', slug=self.package.slug)
            return super().dispatch(request, *args, **kwargs)
        except Http404:
            messages.error(request, "Package non trouvé")
            return redirect('make_packages:package-list')

class PackageBookingListView(LoginRequiredMixin, ListView):
    model = PackageBooking
    template_name = 'make_packages/booking_list.html'
    context_object_name = 'bookings'
    paginate_by = 10

    def get_queryset(self):
        queryset = PackageBooking.objects.all()
        
        # Filtrer par statut si spécifié
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)

        # Si l'utilisateur n'est pas staff, ne montrer que ses réservations
        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)
        
        return queryset.order_by('-booking_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_status'] = self.request.GET.get('status', '')
        return context

class PackageBookingDetailView(LoginRequiredMixin, DetailView):
    model = PackageBooking
    template_name = 'make_packages/booking_detail.html'

    def get_queryset(self):
        if self.request.user.is_staff:
            return PackageBooking.objects.all()
        return PackageBooking.objects.filter(user=self.request.user)

@login_required
def download_booking_invoice(request, pk):
    """Vue pour télécharger la facture PDF d'une réservation"""
    from .utils import generate_booking_invoice_pdf
    
    booking = get_object_or_404(PackageBooking, pk=pk)
    
    # Vérifier les permissions
    if not request.user.is_staff and request.user != booking.user:
        return HttpResponse(status=403)
    
    # Générer le PDF
    try:
        pdf_buffer = generate_booking_invoice_pdf(booking)
        
        # Créer la réponse HTTP
        response = HttpResponse(pdf_buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="facture_reservation_{pk}.pdf"'
        
        return response
    except Exception as e:
        logger.error(f"Erreur lors de la génération de la facture PDF: {str(e)}")
        messages.error(request, "Une erreur est survenue lors de la génération de la facture.")
        return redirect('make_packages:booking-detail', pk=pk)

# Supprimer ou commenter l'ancienne fonction package_detail
# def package_detail(request, slug):
#     ...

def check_packages(request):
    """Vue de débogage pour vérifier les packages"""
    packages = TravelPackage.objects.all()
    context = {
        'packages_count': packages.count(),
        'packages': packages,
    }
    # Imprimer les informations de débogage
    print(f"Nombre total de packages : {packages.count()}")
    for package in packages:
        print(f"Package : {package.title}, Slug : {package.slug}, Available : {package.available}")
    
    return render(request, 'make_packages/debug_packages.html', context)

@login_required
def update_booking_status(request, pk):
    booking = get_object_or_404(PackageBooking, pk=pk)
    
    # Si c'est une requête GET, retourner les informations actuelles
    if request.method == 'GET':
        return JsonResponse({
            'status': 'success',
            'current_status': booking.get_status_display(),
            'can_confirm': request.user.is_staff and booking.status == 'pending',
            'can_cancel': booking.status not in ['cancelled', 'paid'],
            'can_mark_paid': request.user.is_staff and booking.status == 'confirmed'
        })
    
    # Pour les requêtes POST, garder la logique existante
    if request.method == 'POST':
        action = request.POST.get('action')
        
        # Vérifier les permissions
        if not request.user.is_staff and request.user != booking.user:
            raise PermissionDenied("Vous n'avez pas la permission d'effectuer cette action.")
        
        # Vérifier que l'action est valide
        if action not in ['confirm', 'cancel', 'mark_paid']:
            return JsonResponse({'status': 'error', 'message': 'Action invalide'}, status=400)
        
        # Seuls les admins peuvent confirmer et marquer comme payé
        if action in ['confirm', 'mark_paid'] and not request.user.is_staff:
            raise PermissionDenied("Seuls les administrateurs peuvent effectuer cette action.")
        
        try:
            with transaction.atomic():
                if action == 'confirm' and booking.status == 'pending':
                    booking.status = 'confirmed'
                    message = "Réservation confirmée avec succès"
                elif action == 'cancel' and booking.status not in ['cancelled', 'paid']:
                    booking.status = 'cancelled'
                    message = "Réservation annulée avec succès"
                elif action == 'mark_paid' and booking.status == 'confirmed':
                    booking.status = 'paid'
                    message = "Paiement confirmé avec succès"
                else:
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Action impossible dans le statut actuel'
                    }, status=400)

                booking.save()
            
                # Envoyer l'email de mise à jour du statut via la tâche Celery
                try:
                    queue_booking_status_update(booking.id, booking.status)
                except Exception as e:
                    logger.error(f"Erreur lors de l'envoi de l'email de mise à jour: {str(e)}")
                    # Ne pas bloquer la mise à jour du statut si l'email échoue
                
                return JsonResponse({
                    'status': 'success',
                    'message': message,
                    'new_status': booking.get_status_display(),
                    'new_status_code': booking.status
                })

        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour du statut: {str(e)}")
            return JsonResponse({
                'status': 'error',
                'message': "Une erreur est survenue lors de la mise à jour du statut"
            }, status=500)
    
    # Si la méthode n'est ni GET ni POST
    return JsonResponse({
        'status': 'error',
        'message': 'Méthode non autorisée'
    }, status=405)
