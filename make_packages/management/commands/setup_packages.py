from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Configure les données initiales pour l\'application make_packages'

    def handle(self, *args, **kwargs):
        fixtures = [
            'make_packages/fixtures/initial_categories.json',
            'make_packages/fixtures/initial_services.json',
            'make_packages/fixtures/initial_packages.json',
            'make_packages/fixtures/initial_images.json',
        ]

        for fixture in fixtures:
            self.stdout.write(f'Application de {fixture}...')
            try:
                call_command('loaddata', fixture)
                self.stdout.write(self.style.SUCCESS(f'Fixture {fixture} appliquée avec succès'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Erreur lors de l\'application de {fixture}: {str(e)}'))
                return

        self.stdout.write(self.style.SUCCESS('Configuration terminée avec succès')) 