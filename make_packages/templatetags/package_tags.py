from django import template
from django.utils import timezone
from datetime import timedelta

register = template.Library()

@register.filter
def days_remaining(validity_end):
    """Calcule le nombre de jours restants jusqu'à la date de fin"""
    if not validity_end:
        return None
    today = timezone.now().date()
    if isinstance(validity_end, str):
        from datetime import datetime
        validity_end = datetime.strptime(validity_end, '%Y-%m-%d').date()
    delta = validity_end - today
    return delta.days

@register.filter
def is_flash_offer(validity_end):
    """Vérifie si c'est une offre flash (15 jours ou moins)"""
    days = days_remaining(validity_end)
    return days is not None and days <= 15 and days >= 0

