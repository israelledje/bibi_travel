from rest_framework import serializers
from .models import Service, ServiceRequest, ServiceComment

class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ['id', 'name', 'description', 'is_active']

class ServiceRequestSerializer(serializers.ModelSerializer):
    service = ServiceSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = ServiceRequest
        fields = ['id', 'service', 'description', 'status', 'status_display', 
                 'created_at', 'updated_at', 'quoted_price'] 