from django.views.generic import TemplateView
from django.utils.text import slugify
from django.db.models import Count, Sum
from make_packages.models import TravelPackage, PackageCategory, PackageBooking

class HomeView(TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Récupérer les packages mis en avant
        featured_packages = TravelPackage.objects.filter(
            featured=True,
            available=True
        )

        # S'assurer que chaque package a un slug valide
        for package in featured_packages:
            if not package.slug:
                # Générer un slug si manquant
                base_slug = slugify(package.title)
                slug = base_slug
                counter = 1
                while TravelPackage.objects.filter(slug=slug).exclude(pk=package.pk).exists():
                    slug = f"{base_slug}-{counter}"
                    counter += 1
                package.slug = slug
                package.save()

        highlight_categories = PackageCategory.objects.annotate(
            package_count=Count('travelpackage')
        ).filter(package_count__gt=0).order_by('-package_count')[:6]

        total_travelers = PackageBooking.objects.aggregate(
            total=Sum('number_of_travelers')
        )['total'] or 0

        context['featured_packages'] = featured_packages[:6]
        context['recent_promotions'] = TravelPackage.objects.filter(
            available=True,
            has_promotion=True
        ).order_by('promotion_price')[:3]
        context['recently_added'] = TravelPackage.objects.filter(
            available=True
        ).order_by('-created_at')[:3]
        context['highlight_categories'] = highlight_categories
        context['home_metrics'] = {
            'packages': TravelPackage.objects.filter(available=True).count(),
            'destinations': TravelPackage.objects.filter(
                available=True
            ).values('destination').distinct().count(),
            'travelers': total_travelers,
            'bookings': PackageBooking.objects.count(),
        }
        return context
