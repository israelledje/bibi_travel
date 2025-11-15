from rest_framework import serializers
from .models import TravelPackage, Service, PackageCategory, PackageBooking, PackageImage

class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ['id', 'name', 'description']

class PackageCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PackageCategory
        fields = ['id', 'name', 'description', 'icon']

class PackageImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = PackageImage
        fields = ['id', 'image', 'is_main', 'caption']

class TravelPackageSerializer(serializers.ModelSerializer):
    category = PackageCategorySerializer(read_only=True)
    services = ServiceSerializer(many=True, read_only=True)
    images = PackageImageSerializer(many=True, read_only=True)
    is_valid = serializers.BooleanField(read_only=True)
    is_bookable = serializers.BooleanField(read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)

    class Meta:
        model = TravelPackage
        fields = [
            'id', 'title', 'slug', 'description', 'price',
            'image', 'available', 'validity_start', 'validity_end',
            'services', 'created_at', 'updated_at', 'has_promotion',
            'promotion_price', 'promotion_text', 'destination',
            'duration', 'max_travelers', 'featured', 'category',
            'images', 'is_valid', 'is_bookable', 'discount_percentage'
        ]

class PackageBookingSerializer(serializers.ModelSerializer):
    package = TravelPackageSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = PackageBooking
        fields = [
            'id', 'package', 'booking_date', 'travel_date',
            'number_of_travelers', 'status', 'status_display',
            'total_price'
        ]
        read_only_fields = ['booking_date', 'total_price']

    def validate_travel_date(self, value):
        """Valide que la date de voyage est dans la période de validité du package"""
        package = self.context['package']
        if value < package.validity_start or value > package.validity_end:
            raise serializers.ValidationError(
                "La date de voyage doit être dans la période de validité du package"
            )
        return value

    def validate_number_of_travelers(self, value):
        """Valide que le nombre de voyageurs ne dépasse pas le maximum autorisé"""
        package = self.context['package']
        if value > package.max_travelers:
            raise serializers.ValidationError(
                f"Le nombre maximum de voyageurs pour ce package est de {package.max_travelers}"
            )
        return value

    def create(self, validated_data):
        """Crée une nouvelle réservation en calculant le prix total"""
        package = self.context['package']
        user = self.context['request'].user
        
        # Calcul du prix total
        price_per_person = package.promotion_price if package.has_promotion else package.price
        total_price = price_per_person * validated_data['number_of_travelers']
        
        booking = PackageBooking.objects.create(
            package=package,
            user=user,
            total_price=total_price,
            **validated_data
        )
        return booking 