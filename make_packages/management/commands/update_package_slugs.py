from django.core.management.base import BaseCommand
from make_packages.models import TravelPackage
from django.utils.text import slugify

class Command(BaseCommand):
    help = 'Met à jour les slugs manquants des packages'

    def handle(self, *args, **options):
        packages = TravelPackage.objects.filter(slug__isnull=True) | TravelPackage.objects.filter(slug='')
        count = 0
        
        for package in packages:
            if package.title:
                base_slug = slugify(package.title)
                slug = base_slug
                counter = 1
                
                while TravelPackage.objects.filter(slug=slug).exclude(pk=package.pk).exists():
                    slug = f"{base_slug}-{counter}"
                    counter += 1
                
                package.slug = slug
                package.save()
                count += 1
            else:
                package.slug = f"package-{package.pk}"
                package.save()
                count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Successfully updated {count} package slugs')
        )
