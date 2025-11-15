from django.urls import path
from . import views

app_name = 'make_packages'

urlpatterns = [
    # Packages URLs
    path('', views.PackageListView.as_view(), name='package-list'),
    # Mettre new/ avant le détail pour éviter les conflits
    path('package/new/', views.PackageCreateView.as_view(), name='package-create'),
    # Utiliser PackageDetailView au lieu de package_detail
    path('package/<slug:slug>/', views.PackageDetailView.as_view(), name='package-detail'),
    path('package/<int:pk>/update/', views.PackageUpdateView.as_view(), name='package-update'),
    path('package/<int:pk>/delete/', views.PackageDeleteView.as_view(), name='package-delete'),
    
    # Services URLs
    path('services/', views.ServiceListView.as_view(), name='service-list'),
    path('service/new/', views.ServiceCreateView.as_view(), name='service-create'),
    path('service/<int:pk>/update/', views.ServiceUpdateView.as_view(), name='service-update'),
    path('service/<int:pk>/delete/', views.ServiceDeleteView.as_view(), name='service-delete'),
    
    # Booking URLs
    path('package/<slug:slug>/book/', views.PackageBookingCreateView.as_view(), name='package-booking'),
    path('bookings/', views.PackageBookingListView.as_view(), name='booking-list'),
    path('booking/<int:pk>/', views.PackageBookingDetailView.as_view(), name='booking-detail'),
    path('booking/<int:pk>/update-status/', views.update_booking_status, name='booking-status-update'),
    path('booking/<int:pk>/invoice/', views.download_booking_invoice, name='booking-invoice'),
]
