from make_packages.models import TravelPackage

def packages_count(request):
    """Context processor pour ajouter le nombre de packages disponibles"""
    return {
        'packages_count': TravelPackage.objects.filter(available=True).count()
    }

