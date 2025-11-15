from rest_framework import viewsets
from .serializers import PackageSerializer
from .models import TravelPackage

class PackageViewSet(viewsets.ModelViewSet):
    queryset = TravelPackage.objects.all()
    serializer_class = PackageSerializer
    lookup_field = 'slug' 