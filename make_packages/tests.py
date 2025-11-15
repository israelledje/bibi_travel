from django.test import TestCase, Client
from django.core.files.uploadedfile import SimpleUploadedFile

class PackageAPITests(TestCase):
    def setUp(self):
        self.client = Client()
        # Créer des données de test
        
    def test_api_list_packages(self):
        response = self.client.get('/api/packages/')
        self.assertEqual(response.status_code, 200)
        
    def test_package_creation_with_image(self):
        image = SimpleUploadedFile(
            "test.jpg",
            b"file_content",
            content_type="image/jpeg"
        )
        # Tester la création avec image
