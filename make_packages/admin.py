from django.contrib import admin
from .models import TravelPackage, Service, PackageCategory, PackageBooking, PackageImage

# Register your models here.

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name', 'description')

@admin.register(PackageCategory)
class PackageCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

class PackageImageInline(admin.TabularInline):
    model = PackageImage
    extra = 1

@admin.register(TravelPackage)
class TravelPackageAdmin(admin.ModelAdmin):
    list_display = ('title', 'destination', 'price', 'available', 'validity_start', 'validity_end', 'has_promotion', 'featured')
    list_filter = ('available', 'has_promotion', 'featured', 'category')
    search_fields = ('title', 'description', 'destination')
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('services',)
    inlines = [PackageImageInline]
    prepopulated_fields = {'slug': ('title',)}
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('title', 'slug', 'description', 'destination', 'category')
        }),
        ('Images et médias', {
            'fields': ('image',)
        }),
        ('Tarification', {
            'fields': ('price', 'has_promotion', 'promotion_price', 'promotion_text')
        }),
        ('Disponibilité', {
            'fields': ('available', 'validity_start', 'validity_end', 'duration', 'max_travelers')
        }),
        ('Services et options', {
            'fields': ('services', 'featured')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(PackageBooking)
class PackageBookingAdmin(admin.ModelAdmin):
    list_display = ('package', 'user', 'travel_date', 'number_of_travelers', 'total_price', 'status', 'booking_date')
    list_filter = ('status', 'travel_date', 'booking_date')
    search_fields = ('package__title', 'user__username', 'user__email')
    readonly_fields = ('booking_date', 'total_price')
    
    fieldsets = (
        ('Informations de réservation', {
            'fields': ('package', 'user', 'travel_date', 'number_of_travelers')
        }),
        ('Statut et paiement', {
            'fields': ('status', 'total_price')
        }),
        ('Métadonnées', {
            'fields': ('booking_date',),
            'classes': ('collapse',)
        }),
    )
