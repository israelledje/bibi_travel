# 🌍 BIBI TRAVELS

**Votre partenaire de confiance pour des voyages inoubliables en Afrique centrale vers Dubaï**

## 📋 Description

BIBI TRAVELS est une plateforme web complète de gestion de voyages et de services connexes (visas, billets d'avion, transport de marchandises). Le site offre une expérience moderne avec un système de réservation de packages, un suivi en temps réel des demandes de services et un tableau de bord analytics avancé pour les administrateurs.

## ✨ Fonctionnalités principales

### Pour les clients
- 🎫 **Réservation de packages de voyage** avec système de paiement intégré
- 📝 **Demandes de services** (visas, billets d'avion, cargo)
- 👤 **Gestion de profil** avec avatars personnalisables
- 📧 **Notifications par email** pour chaque étape
- 🌐 **Multilingue** (Français/Anglais)
- 📱 **Design responsive** optimisé mobile

### Pour les administrateurs
- 📊 **Dashboard Analytics** avec statistiques en temps réel
- 👥 **Tracking des visiteurs** (localisation, appareil, pages vues)
- 🎯 **Gestion des réservations** et demandes de services
- 📦 **Gestion des packages** et services
- 📄 **Génération automatique de factures PDF**
- 🔔 **Système de notifications** en temps réel

## 🛠️ Technologies utilisées

### Backend
- **Django 5.1** - Framework web Python
- **PostgreSQL** - Base de données
- **Celery** - Tâches asynchrones
- **Redis** - Cache et broker Celery
- **Django Channels** - WebSockets pour les notifications temps réel

### Frontend
- **HTML5, CSS3, JavaScript**
- **Font Awesome** - Icônes
- **Google Fonts (Inter)** - Typographie moderne
- **Chart.js** - Graphiques (dashboard)

### Autres
- **WeasyPrint** - Génération de PDF
- **django-crispy-forms** - Formulaires Bootstrap 5
- **Pillow** - Traitement d'images

## 📦 Installation

### Prérequis
- Python 3.10+
- PostgreSQL 14+
- Redis 6+
- Node.js (optionnel, pour le développement frontend)

### 1. Cloner le dépôt
```bash
git clone https://github.com/votre-username/bibitravels.git
cd bibitravels
```

### 2. Créer un environnement virtuel
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Configurer les variables d'environnement
```bash
# Copier le fichier exemple
cp .env.example .env

# Éditer .env avec vos vraies valeurs
# Générer une SECRET_KEY avec:
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Créer la base de données PostgreSQL
```bash
# Se connecter à PostgreSQL
psql -U postgres

# Créer la base de données
CREATE DATABASE bibitravels_db;
CREATE USER your_db_user WITH PASSWORD 'your_db_password';
ALTER ROLE your_db_user SET client_encoding TO 'utf8';
ALTER ROLE your_db_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE your_db_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE bibitravels_db TO your_db_user;
\q
```

### 6. Appliquer les migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Créer un superutilisateur
```bash
python manage.py createsuperuser
```

### 8. Charger les données initiales (optionnel)
```bash
python manage.py loaddata b_services/fixtures/initial_services.json
python manage.py loaddata make_packages/fixtures/initial_categories.json
python manage.py loaddata make_packages/fixtures/initial_packages.json
```

### 9. Collecter les fichiers statiques
```bash
python manage.py collectstatic --noinput
```

### 10. Démarrer le serveur de développement
```bash
# Terminal 1 - Django
python manage.py runserver

# Terminal 2 - Celery Worker
celery -A bibitravels worker -l info

# Terminal 3 - Celery Beat (tâches planifiées)
celery -A bibitravels beat -l info
```

Le site sera accessible à : **http://localhost:8000**

## 📁 Structure du projet

```
bibitravels/
├── bibitravels/          # Configuration principale Django
├── b_services/           # App de gestion des services
├── make_packages/        # App de gestion des packages de voyage
├── users/                # App de gestion des utilisateurs
├── templates/            # Templates globaux
├── static/               # Fichiers statiques (CSS, JS, images)
├── media/                # Fichiers uploadés par les utilisateurs
├── locale/               # Fichiers de traduction
├── manage.py             # Script de gestion Django
├── requirements.txt      # Dépendances Python
└── README.md            # Ce fichier
```

## 🚀 Déploiement

### Variables d'environnement de production
```bash
DEBUG=False
ALLOWED_HOSTS=votre-domaine.com,www.votre-domaine.com
# ... autres configurations
```

### Commandes de déploiement
```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py compilemessages
```

## 🔒 Sécurité

- ✅ Authentification sécurisée avec hachage des mots de passe
- ✅ Protection CSRF activée
- ✅ XSS protection
- ✅ Clickjacking protection
- ✅ Variables sensibles dans .env
- ✅ HTTPS recommandé en production

## 📧 Contact

**BIBI TRAVELS**
- 📞 Téléphone : +237 694 82 78 81
- ✉️ Email : info@bibitravels.ne
- 📍 Adresse : Yaoundé, Rond point Nlongkak, Cameroun

## 📄 Licence

Ce projet est privé et propriétaire de BIBI TRAVELS.

## 👨‍💻 Développement

### Contribuer
1. Créer une branche : `git checkout -b feature/ma-fonctionnalite`
2. Commit : `git commit -m "Ajout de ma fonctionnalité"`
3. Push : `git push origin feature/ma-fonctionnalite`
4. Créer une Pull Request

### Tests
```bash
python manage.py test
```

## 🆘 Support

Pour toute question ou problème, contactez l'équipe de développement.

---

**Développé avec ❤️ pour BIBI TRAVELS**

