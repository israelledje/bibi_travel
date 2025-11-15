import os
from celery import Celery

# Définir les paramètres par défaut de Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bibitravels.settings')

# Créer l'instance Celery
app = Celery('bibitravels')

# Charger la configuration depuis Django settings
app.config_from_object('django.conf:settings', namespace='CELERY')

# Découverte automatique des tâches dans les applications Django
app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}') 