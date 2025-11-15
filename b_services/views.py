from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView, UpdateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy, reverse
from django.http import JsonResponse, HttpResponse
from django.db.models import Count, Avg, ExpressionWrapper, F, DurationField, Q, Sum, Max, Min
from django.utils.http import urlencode
from django.utils.translation import gettext_lazy as _
from django.db.models.functions import TruncMonth, TruncDay, TruncHour
from django.utils import timezone
from datetime import timedelta
from .models import Service, ServiceRequest, ServiceRequestComment, Visitor, PageView
from .forms import ServiceForm, ServiceRequestForm, ServiceCommentForm
from .tasks import notify_new_service_request, notify_status_change
from .utils import generate_service_request_pdf
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.db.models import Prefetch
from django.utils import timezone

class ServiceListView(ListView):
    model = Service
    template_name = 'b_services/service_list.html'
    context_object_name = 'services'
    
    def get_queryset(self):
        return Service.objects.filter(is_active=True)

class ServiceCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Service
    form_class = ServiceForm
    template_name = 'b_services/service_form.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_success_url(self):
        messages.success(self.request, _('Service créé avec succès.'))
        return reverse_lazy('b_services:service_list')

class ServiceUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Service
    form_class = ServiceForm
    template_name = 'b_services/service_form.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_success_url(self):
        messages.success(self.request, _('Service modifié avec succès.'))
        return reverse_lazy('b_services:service_list')

@login_required
def service_request_redirect(request):
    service_id = request.GET.get('service')
    if service_id:
        return redirect('b_services:request_create', service_id=service_id)
    return redirect('b_services:service_list')

class ServiceRequestCreateView(LoginRequiredMixin, CreateView):
    model = ServiceRequest
    form_class = ServiceRequestForm
    template_name = 'b_services/service_request_form.html'
    
    def get_success_url(self):
        # Rediriger vers la page de détail de la demande créée
        return reverse('b_services:request_detail', kwargs={'pk': self.object.pk})
    
    def get_initial(self):
        initial = super().get_initial()
        service_id = self.kwargs.get('service_id')
        if service_id:
            initial['service'] = service_id
        return initial

    def get_login_url(self):
        service_id = self.kwargs.get('service_id')
        base_url = reverse('users:login')
        next_url = reverse('b_services:request_create', kwargs={'service_id': service_id})
        return f"{base_url}?{urlencode({'next': next_url})}"

    def form_valid(self, form):
        form.instance.client = self.request.user
        response = super().form_valid(form)
        
        # Déclencher la notification de manière asynchrone
        notify_new_service_request.delay(self.object.id)
        
        messages.success(self.request, _('Votre demande a été soumise avec succès.'))
        return response

class ServiceRequestDetailView(LoginRequiredMixin, DetailView):
    model = ServiceRequest
    template_name = 'b_services/service_request_detail.html'
    context_object_name = 'request'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comment_form'] = ServiceCommentForm()
        if self.request.user.is_staff:
            context['comments'] = self.object.comments.all()
        else:
            context['comments'] = self.object.comments.filter(is_internal=False)
        return context

@login_required
def update_request_status(request, pk):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    service_request = get_object_or_404(ServiceRequest, pk=pk)
    old_status = service_request.status
    new_status = request.POST.get('status')
    
    if new_status in dict(ServiceRequest.STATUS_CHOICES):
        service_request.status = new_status
        service_request.save()
        
        # Notification asynchrone du changement de statut
        notify_status_change.delay(service_request.id, old_status)
        
        # Créer un commentaire automatique pour le changement de statut
        ServiceRequestComment.objects.create(
            request=service_request,
            author=request.user,
            comment=f"Statut changé de '{service_request.get_status_display(old_status)}' à '{service_request.get_status_display()}'",
            is_internal=True
        )
        
        return JsonResponse({
            'status': 'success',
            'new_status': service_request.get_status_display()
        })
    
    return JsonResponse({'error': 'Invalid status'}, status=400)

@login_required
def add_comment(request, pk):
    service_request = get_object_or_404(ServiceRequest, pk=pk)
    
    if request.method == 'POST':
        form = ServiceCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.service_request = service_request
            comment.author = request.user
            comment.is_internal = request.user.is_staff and form.cleaned_data.get('is_internal', False)
            comment.save()
            
            return JsonResponse({
                'status': 'success',
                'comment': {
                    'author': comment.author.get_full_name() or comment.author.email,
                    'comment': comment.comment,
                    'created_at': comment.created_at.strftime('%d/%m/%Y %H:%M'),
                    'is_internal': comment.is_internal
                }
            })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

class UserRequestListView(LoginRequiredMixin, ListView):
    model = ServiceRequest
    template_name = 'b_services/user_request_list.html'
    context_object_name = 'requests'
    
    def get_queryset(self):
        return ServiceRequest.objects.filter(client=self.request.user).order_by('-created_at')

class ServiceDashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'b_services/dashboard.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        today = now.date()
        yesterday = today - timedelta(days=1)
        last_7_days = today - timedelta(days=7)
        last_30_days = today - timedelta(days=30)
        
        # ========== STATISTIQUES DES SERVICES ==========
        context['total_requests'] = ServiceRequest.objects.count()
        context['pending_requests'] = ServiceRequest.objects.filter(status='pending').count()
        context['processing_requests'] = ServiceRequest.objects.filter(status='processing').count()
        context['completed_requests'] = ServiceRequest.objects.filter(status='completed').count()
        
        # Statistiques détaillées par service
        service_stats = Service.objects.filter(is_active=True).annotate(
            request_count=Count('requests', distinct=True),
            pending_count=Count('requests', filter=Q(requests__status='pending'), distinct=True),
            processing_count=Count('requests', filter=Q(requests__status='processing'), distinct=True),
            completed_count=Count('requests', filter=Q(requests__status='completed'), distinct=True),
        ).order_by('-request_count')
        
        formatted_stats = []
        for stat in service_stats:
            completed_requests = stat.requests.filter(status='completed')
            avg_time = None
            if completed_requests.exists():
                total_seconds = 0
                count = 0
                for req in completed_requests:
                    delta = req.updated_at - req.created_at
                    total_seconds += delta.total_seconds()
                    count += 1
                if count > 0:
                    avg_seconds = total_seconds / count
                    days = int(avg_seconds // 86400)
                    hours = int((avg_seconds % 86400) // 3600)
                    if days > 0:
                        avg_time = f"{days}j {hours}h"
                    elif hours > 0:
                        avg_time = f"{hours}h"
                    else:
                        minutes = int((avg_seconds % 3600) // 60)
                        avg_time = f"{minutes}min"
            
            formatted_stats.append({
                'name': stat.name,
                'request_count': stat.request_count or 0,
                'pending_count': stat.pending_count or 0,
                'processing_count': stat.processing_count or 0,
                'completed_count': stat.completed_count or 0,
                'avg_completion_time': avg_time or "N/A"
            })
        
        context['service_stats'] = formatted_stats
        context['recent_requests'] = ServiceRequest.objects.select_related(
            'client', 'service'
        ).order_by('-created_at')[:10]
        
        # ========== STATISTIQUES DES VISITEURS ==========
        # Visiteurs totaux
        context['total_visitors'] = Visitor.objects.filter(is_bot=False).count()
        context['unique_visitors_today'] = Visitor.objects.filter(
            is_bot=False,
            last_visit__date=today
        ).count()
        context['unique_visitors_week'] = Visitor.objects.filter(
            is_bot=False,
            last_visit__gte=last_7_days
        ).count()
        context['unique_visitors_month'] = Visitor.objects.filter(
            is_bot=False,
            last_visit__gte=last_30_days
        ).count()
        
        # Visiteurs en ligne (dernières 5 minutes)
        online_threshold = now - timedelta(minutes=5)
        context['visitors_online'] = Visitor.objects.filter(
            is_bot=False,
            last_visit__gte=online_threshold
        ).count()
        
        # Pages vues
        context['total_page_views'] = PageView.objects.count()
        context['page_views_today'] = PageView.objects.filter(
            created_at__date=today
        ).count()
        context['page_views_week'] = PageView.objects.filter(
            created_at__gte=last_7_days
        ).count()
        context['page_views_month'] = PageView.objects.filter(
            created_at__gte=last_30_days
        ).count()
        
        # Top pages visitées
        context['top_pages'] = PageView.objects.values('path').annotate(
            view_count=Count('id')
        ).order_by('-view_count')[:10]
        
        # Visiteurs récents
        context['recent_visitors'] = Visitor.objects.filter(
            is_bot=False
        ).select_related('user').order_by('-last_visit')[:20]
        
        # Répartition par pays
        context['visitors_by_country'] = Visitor.objects.filter(
            is_bot=False,
            country__isnull=False
        ).exclude(country='').values('country').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Répartition par appareil
        context['visitors_by_device'] = Visitor.objects.filter(
            is_bot=False,
            device_type__isnull=False
        ).exclude(device_type='').values('device_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Répartition par navigateur
        context['visitors_by_browser'] = Visitor.objects.filter(
            is_bot=False,
            browser__isnull=False
        ).exclude(browser='').values('browser').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Répartition par OS
        context['visitors_by_os'] = Visitor.objects.filter(
            is_bot=False,
            os__isnull=False
        ).exclude(os='').values('os').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Statistiques horaires (dernières 24h)
        last_24h = now - timedelta(hours=24)
        hourly_stats = PageView.objects.filter(
            created_at__gte=last_24h
        ).annotate(
            hour=TruncHour('created_at')
        ).values('hour').annotate(
            count=Count('id')
        ).order_by('hour')
        context['hourly_stats'] = list(hourly_stats)
        
        # Statistiques quotidiennes (derniers 30 jours)
        daily_stats = PageView.objects.filter(
            created_at__gte=last_30_days
        ).annotate(
            day=TruncDay('created_at')
        ).values('day').annotate(
            count=Count('id')
        ).order_by('day')
        context['daily_stats'] = list(daily_stats)
        
        # Visiteurs authentifiés vs anonymes
        context['authenticated_visitors'] = Visitor.objects.filter(
            is_bot=False,
            user__isnull=False
        ).count()
        context['anonymous_visitors'] = Visitor.objects.filter(
            is_bot=False,
            user__isnull=True
        ).count()
        
        # Top référents
        context['top_referrers'] = Visitor.objects.filter(
            is_bot=False,
            referrer__isnull=False
        ).exclude(referrer='').values('referrer').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Langues des visiteurs
        context['visitors_by_language'] = Visitor.objects.filter(
            is_bot=False,
            language__isnull=False
        ).exclude(language='').values('language').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        return context

@login_required
def download_request_pdf(request, pk):
    service_request = get_object_or_404(ServiceRequest, pk=pk)
    
    # Vérifier les permissions
    if not request.user.is_staff and request.user != service_request.client:
        return HttpResponse(status=403)
    
    # Générer le PDF
    pdf_buffer = generate_service_request_pdf(service_request)
    
    # Créer la réponse HTTP
    response = HttpResponse(pdf_buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="service_request_{pk}.pdf"'
    
    return response

class PendingRequestsView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = ServiceRequest
    template_name = 'b_services/pending_requests.html'
    context_object_name = 'requests'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_queryset(self):
        # Récupère toutes les demandes qui ne sont pas terminées ou annulées
        return ServiceRequest.objects.exclude(
            status__in=['completed', 'cancelled']
        ).select_related(
            'client', 'service'
        ).order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['services'] = Service.objects.filter(is_active=True)
        
        # Filtres
        status = self.request.GET.get('status')
        service = self.request.GET.get('service')
        
        # Application des filtres si présents
        queryset = self.get_queryset()
        if status:
            queryset = queryset.filter(status=status)
        if service:
            queryset = queryset.filter(service_id=service)
            
        context['requests'] = queryset
        context['current_status'] = status
        context['current_service'] = service
        context['status_choices'] = [
            ('pending', _('En attente')),
            ('processing', _('En traitement')),
        ]
        
        return context

@csrf_protect
@require_http_methods(["POST"])
def update_service_status(request, service_id):
    if not request.user.is_staff:
        raise PermissionDenied
    # ... reste du code ...

def service_list(request):
    services = Service.objects.select_related('category')\
        .prefetch_related(
            Prefetch('requests',
                    queryset=ServiceRequest.objects.filter(
                        created_at__gte=timezone.now() - timezone.timedelta(days=30)
                    ),
                    to_attr='recent_requests'
            )
        )\
        .annotate(
            request_count=Count('requests', filter=Q(requests__status='completed'))
        )
    # ... reste du code ...
