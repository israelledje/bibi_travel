from django.urls import path
from . import views

app_name = 'b_services'

urlpatterns = [
    path('', views.ServiceListView.as_view(), name='service_list'),
    path('create/', views.ServiceCreateView.as_view(), name='service_create'),
    path('<int:pk>/edit/', views.ServiceUpdateView.as_view(), name='service_update'),
    path('request/new/<int:service_id>/', views.ServiceRequestCreateView.as_view(), name='request_create'),
    path('request/<int:pk>/', views.ServiceRequestDetailView.as_view(), name='request_detail'),
    path('request/<int:pk>/status/', views.update_request_status, name='update_status'),
    path('request/<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('dashboard/', views.ServiceDashboardView.as_view(), name='dashboard'),
    path('request/<int:pk>/pdf/', views.download_request_pdf, name='request_pdf'),
    path('my-requests/', views.UserRequestListView.as_view(), name='my_requests'),
    path('requests/pending/', views.PendingRequestsView.as_view(), name='pending_requests'),
    path('request/<int:pk>/pdf/', views.download_request_pdf, name='download_pdf'),
] 