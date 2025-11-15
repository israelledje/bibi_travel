import io
from datetime import date, timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from PIL import Image

# Models from apps
from b_services.models import Service as BService
from make_packages.models import (
    Service as PService,
    PackageCategory,
    TravelPackage,
    PackageBooking,
)


class Command(BaseCommand):
    help = "Provisionne la plateforme avec des données de base (services, catégories, packages, réservations)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Supprime les données existantes liées aux entités seedées avant réinsertion.",
        )

    def handle(self, *args, **options):
        with transaction.atomic():
            if options.get("flush"):
                self._flush_seeded_data()

            user = self._ensure_sample_user()
            self.stdout.write(self.style.SUCCESS(f"Utilisateur de test prêt: {user.email}"))

            b_services = self._seed_basic_b_services()
            self.stdout.write(self.style.SUCCESS(f"Services (b_services) créés/présents: {len(b_services)}"))

            categories = self._seed_package_categories()
            self.stdout.write(self.style.SUCCESS(f"Catégories créées/présentes: {len(categories)}"))

            p_services = self._seed_package_services()
            self.stdout.write(self.style.SUCCESS(f"Services (make_packages) créés/présents: {len(p_services)}"))

            packages = self._seed_travel_packages(categories, p_services)
            self.stdout.write(self.style.SUCCESS(f"Packages créés/présents: {len(packages)}"))

            bookings = self._seed_bookings(user, packages)
            self.stdout.write(self.style.SUCCESS(f"Réservations créées/présentes: {len(bookings)}"))

        self.stdout.write(self.style.SUCCESS("Seed terminé avec succès."))

    # -------------------- helpers --------------------
    def _flush_seeded_data(self):
        PackageBooking.objects.all().delete()
        TravelPackage.objects.all().delete()
        PackageCategory.objects.all().delete()
        PService.objects.all().delete()
        # Ne pas supprimer les services métier existants par prudence

    def _ensure_sample_user(self):
        User = get_user_model()
        user, created = User.objects.get_or_create(
            email="client@example.com",
            defaults={
                "first_name": "Client",
                "last_name": "Démo",
            },
        )
        if created:
            user.set_password("Password123!")
            user.save()
        return user

    def _seed_basic_b_services(self):
        data = [
            {
                "name": "Visa touristique",
                "description": "Assistance complète pour l'obtention de visas touristiques.",
                "service_type": "visa",
                "processing_time": "5-10 jours",
                "required_fields": ["passport_number", "travel_dates"],
                "price_range": "50€ - 150€",
            },
            {
                "name": "Billet d'avion",
                "description": "Recherche et réservation de billets d'avion au meilleur prix.",
                "service_type": "flight",
                "processing_time": "Immédiat",
                "required_fields": ["departure_city", "arrival_city", "travel_class"],
                "price_range": "Selon destination",
            },
            {
                "name": "Fret et Cargo",
                "description": "Transport de marchandises sécurisé et rapide.",
                "service_type": "cargo",
                "processing_time": "3-7 jours",
                "required_fields": ["goods_description", "weight", "dimensions"],
                "price_range": "Sur devis",
            },
        ]
        created = []
        for item in data:
            obj, _ = BService.objects.get_or_create(
                name=item["name"],
                defaults={
                    "description": item["description"],
                    "service_type": item["service_type"],
                    "processing_time": item["processing_time"],
                    "required_fields": item["required_fields"],
                    "price_range": item["price_range"],
                },
            )
            created.append(obj)
        return created

    def _seed_package_categories(self):
        names = [
            ("Aventure", "Expériences extrêmes et nature", "fa-mountain"),
            ("Famille", "Séjours adaptés aux familles", "fa-people-group"),
            ("Luxe", "Expériences haut de gamme", "fa-gem"),
            ("Découverte", "Découverte culturelle et citadine", "fa-city"),
        ]
        out = []
        for name, desc, icon in names:
            obj, _ = PackageCategory.objects.get_or_create(
                name=name, defaults={"description": desc, "icon": icon}
            )
            out.append(obj)
        return out

    def _seed_package_services(self):
        names = [
            ("Hébergement", "Hôtels 3-5 étoiles"),
            ("Transport", "Vols A/R inclus"),
            ("Visites guidées", "Guides locaux"),
            ("Assurance", "Assurance voyage"),
        ]
        out = []
        for name, desc in names:
            obj, _ = PService.objects.get_or_create(name=name, defaults={"description": desc})
            out.append(obj)
        return out

    def _generate_image_file(self, text: str, size=(800, 600), color=(30, 144, 255)):
        img = Image.new("RGB", size, color=color)
        # Optionally draw text (avoid requiring fonts)
        byte_io = io.BytesIO()
        img.save(byte_io, format="JPEG")
        return ContentFile(byte_io.getvalue(), name=f"{slugify(text)}.jpg")

    def _seed_travel_packages(self, categories, services):
        today = timezone.now().date()
        pkg_defs = [
            {
                "title": "Découverte de Yaoundé",
                "description": "3 jours pour explorer la capitale.",
                "price": 299.99,
                "destination": "Yaoundé",
                "duration": 3,
                "category": self._find_cat(categories, "Découverte"),
                "services": ["Hébergement", "Transport", "Visites guidées"],
                "validity_start": today + timedelta(days=7),
                "validity_end": today + timedelta(days=120),
                "featured": True,
            },
            {
                "title": "Aventure Mont Cameroun",
                "description": "Ascension et trek guidé.",
                "price": 549.00,
                "destination": "Buea",
                "duration": 5,
                "category": self._find_cat(categories, "Aventure"),
                "services": ["Hébergement", "Transport", "Assurance"],
                "validity_start": today + timedelta(days=14),
                "validity_end": today + timedelta(days=150),
                "featured": False,
            },
            {
                "title": "Séjour Luxe à Malabo",
                "description": "Hôtels 5* et expériences premium.",
                "price": 1299.00,
                "destination": "Malabo",
                "duration": 4,
                "category": self._find_cat(categories, "Luxe"),
                "services": ["Hébergement", "Transport", "Visites guidées", "Assurance"],
                "validity_start": today + timedelta(days=21),
                "validity_end": today + timedelta(days=180),
                "featured": True,
                "has_promotion": True,
                "promotion_price": 1099.00,
                "promotion_text": "-15%",
            },
        ]

        out = []
        for d in pkg_defs:
            slug = slugify(d["title"])
            defaults = {
                "description": d["description"],
                "price": d["price"],
                "available": True,
                "validity_start": d["validity_start"],
                "validity_end": d["validity_end"],
                "destination": d["destination"],
                "duration": d["duration"],
                "category": d["category"],
                "featured": d.get("featured", False),
                "has_promotion": d.get("has_promotion", False),
                "promotion_price": d.get("promotion_price"),
                "promotion_text": d.get("promotion_text", ""),
                "slug": slug,
            }
            pkg, created = TravelPackage.objects.get_or_create(title=d["title"], defaults=defaults)
            # If exists, ensure critical fields are up to date minimally
            if not created:
                changed = False
                for k, v in defaults.items():
                    if getattr(pkg, k) != v:
                        setattr(pkg, k, v)
                        changed = True
                if changed:
                    pkg.save()

            # Ensure image exists
            if not pkg.image:
                pkg.image = self._generate_image_file(d["title"])  # type: ignore
                pkg.save()

            # M2M services
            m2m_services = PService.objects.filter(name__in=d["services"]).all()
            pkg.services.set(m2m_services)

            out.append(pkg)
        return out

    def _find_cat(self, categories, name):
        for c in categories:
            if c.name == name:
                return c
        return None

    def _seed_bookings(self, user, packages):
        if not packages:
            return []
        out = []
        sample = [
            {"pkg": packages[0], "nb": 2, "days_from_now": 30, "status": "confirmed"},
            {"pkg": packages[-1], "nb": 1, "days_from_now": 45, "status": "pending"},
        ]
        for item in sample:
            travel_date = date.today() + timedelta(days=item["days_from_now"])
            total_price = item["pkg"].price * item["nb"]  # type: ignore
            obj, _ = PackageBooking.objects.get_or_create(
                package=item["pkg"],
                user=user,
                travel_date=travel_date,
                defaults={
                    "number_of_travelers": item["nb"],
                    "status": item["status"],
                    "total_price": total_price,
                },
            )
            out.append(obj)
        return out
