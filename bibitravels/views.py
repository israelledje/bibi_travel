from django.shortcuts import render
from django.views.generic import TemplateView
from make_packages.models import TravelPackage, PackageBooking
from django.db.models import Count, Sum
from django.utils.translation import gettext as _

class HomeView(TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Packages mis en avant
        context['featured_packages'] = TravelPackage.objects.filter(
            available=True,
            featured=True
        ).order_by('-created_at')[:6]
        
        # Packages en promotion
        context['recent_promotions'] = TravelPackage.objects.filter(
            available=True,
            has_promotion=True
        ).order_by('-created_at')[:3]
        
        # Destinations populaires (exemple statique)
        context['destinations'] = [
            {
                'name': 'Yaoundé',
                'description': _('La capitale politique du Cameroun'),
                'image': 'images/destinations/yaounde.jpg',
                'trips_count': 12
            },
            {
                'name': 'Douala',
                'description': _('La capitale économique du Cameroun'),
                'image': 'images/destinations/douala.jpg',
                'trips_count': 8
            },
            {
                'name': 'Kribi',
                'description': _('La ville balnéaire du Cameroun'),
                'image': 'images/destinations/kribi.jpg',
                'trips_count': 6
            }
        ]
        
        # Témoignages
        context['testimonials'] = [
            {
                'name': 'Jean Dupont',
                'avatar': 'images/avatars/avatar1.png',
                'text': _('Une expérience inoubliable ! L\'équipe de BibiTravels a rendu notre séjour parfait du début à la fin.'),
                'trip': _('Voyage à Dubaï - Décembre 2024'),
                'rating': 5
            },
            {
                'name': 'Marie Martin',
                'avatar': 'images/avatars/avatar2.png',
                'text': _('Service exceptionnel et organisation impeccable. Je recommande vivement !'),
                'trip': _('Voyage à Dubaï - Novembre 2024'),
                'rating': 5
            },
            {
                'name': 'Paul Kouam',
                'avatar': 'images/avatars/avatar3.png',
                'text': _('Un accompagnement de A à Z, de la demande de visa jusqu\'au retour. Merci BibiTravels !'),
                'trip': _('Voyage à Dubaï - Octobre 2024'),
                'rating': 5
            }
        ]
        
        # Métriques pour la page d'accueil
        total_travelers = PackageBooking.objects.aggregate(
            total=Sum('number_of_travelers')
        )['total'] or 0
        
        context['home_metrics'] = {
            'packages': TravelPackage.objects.filter(available=True).count(),
            'destinations': TravelPackage.objects.filter(
                available=True
            ).values('destination').distinct().count(),
            'travelers': total_travelers,
            'bookings': PackageBooking.objects.count(),
        }
        
        return context

class AboutView(TemplateView):
    template_name = 'about.html'

def custom_404(request, exception=None):
    return render(request, '404.html', status=404)

def custom_500(request):
    return render(request, '500.html', status=500)