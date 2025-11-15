from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core import mail
from .models import Service, ServiceRequest, ServiceComment
from .tasks import notify_new_service_request, notify_status_change
from unittest.mock import patch

User = get_user_model()

class ServiceTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Créer un utilisateur normal
        self.user = User.objects.create_user(
            email='user@test.com',
            password='testpass123'
        )
        # Créer un admin
        self.admin = User.objects.create_superuser(
            email='admin@test.com',
            password='adminpass123'
        )
        # Créer un service
        self.service = Service.objects.create(
            name='Visa Dubai',
            description='Service de visa pour Dubai',
            is_active=True
        )

    def test_service_list_view(self):
        """Test de la vue liste des services"""
        response = self.client.get(reverse('b_services:service_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'b_services/service_list.html')
        self.assertContains(response, 'Visa Dubai')

    def test_service_request_creation(self):
        """Test de la création d'une demande de service"""
        self.client.login(email='user@test.com', password='testpass123')
        data = {
            'service': self.service.id,
            'description': 'Test request',
            'preferred_contact_method': 'email',
            'passport_number': 'ABC123',
            'travel_dates': '2024-12-01'
        }
        response = self.client.post(reverse('b_services:request_create'), data)
        self.assertEqual(ServiceRequest.objects.count(), 1)
        self.assertEqual(ServiceRequest.objects.first().client, self.user)

    @patch('b_services.tasks.send_mail')
    def test_notification_task(self, mock_send_mail):
        """Test de la tâche de notification"""
        request = ServiceRequest.objects.create(
            service=self.service,
            client=self.user,
            description='Test request'
        )
        notify_new_service_request(request.id)
        self.assertTrue(mock_send_mail.called)

    def test_status_update(self):
        """Test de la mise à jour du statut"""
        self.client.login(email='admin@test.com', password='adminpass123')
        request = ServiceRequest.objects.create(
            service=self.service,
            client=self.user,
            description='Test request'
        )
        response = self.client.post(
            reverse('b_services:update_status', args=[request.id]),
            {'status': 'confirmed'},
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        request.refresh_from_db()
        self.assertEqual(request.status, 'confirmed')

class ServiceCommentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='user@test.com',
            password='testpass123'
        )
        self.service = Service.objects.create(
            name='Test Service',
            description='Test Description'
        )
        self.service_request = ServiceRequest.objects.create(
            service=self.service,
            client=self.user,
            description='Test request'
        )

    def test_comment_creation(self):
        """Test de la création d'un commentaire"""
        self.client.login(email='user@test.com', password='testpass123')
        data = {
            'comment': 'Test comment',
            'is_internal': False
        }
        response = self.client.post(
            reverse('b_services:add_comment', args=[self.service_request.id]),
            data
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ServiceComment.objects.count(), 1)

    def test_internal_comment_permission(self):
        """Test des permissions pour les commentaires internes"""
        self.client.login(email='user@test.com', password='testpass123')
        data = {
            'comment': 'Test internal comment',
            'is_internal': True
        }
        response = self.client.post(
            reverse('b_services:add_comment', args=[self.service_request.id]),
            data
        )
        comment = ServiceComment.objects.first()
        self.assertFalse(comment.is_internal)  # Un utilisateur normal ne peut pas créer de commentaire interne

class ServiceRequestDetailTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='user@test.com',
            password='testpass123'
        )
        self.admin = User.objects.create_superuser(
            email='admin@test.com',
            password='adminpass123'
        )
        self.service = Service.objects.create(
            name='Test Service',
            description='Test Description'
        )
        self.service_request = ServiceRequest.objects.create(
            service=self.service,
            client=self.user,
            description='Test request'
        )

    def test_detail_view_client(self):
        """Test de la vue détaillée pour un client"""
        self.client.login(email='user@test.com', password='testpass123')
        response = self.client.get(
            reverse('b_services:request_detail', args=[self.service_request.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'b_services/service_request_detail.html')

    def test_detail_view_admin(self):
        """Test de la vue détaillée pour un admin"""
        self.client.login(email='admin@test.com', password='adminpass123')
        response = self.client.get(
            reverse('b_services:request_detail', args=[self.service_request.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue('comments' in response.context)
