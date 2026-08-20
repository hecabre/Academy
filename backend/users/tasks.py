from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

from .utils import send_login_alert_email, send_welcome_email


@shared_task
def send_login_alert_email_task(user_id, ip_address, user_agent):
    """Tarea async disparada en cada login exitoso; no bloquea la respuesta del login."""
    User = get_user_model()
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return

    send_login_alert_email(user, ip_address, user_agent, timezone.now())


@shared_task
def send_welcome_email_task(user_id):
    """Tarea async disparada al verificar la cuenta."""
    User = get_user_model()
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return

    send_welcome_email(user)
