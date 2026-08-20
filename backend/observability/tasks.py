import logging

from celery import shared_task
from django.conf import settings

from . import plane_client

logger = logging.getLogger(__name__)


@shared_task
def create_plane_issue_task(title, description_html='', priority='urgent', state_id=None):
    """Crea el issue de forma asíncrona (una llamada HTTP a Plane no debe
    bloquear ni arriesgar el request/webhook que la disparó) y nunca
    relanza: si Plane está caído o mal configurado, se loguea y ya —una
    alerta rota no debe convertirse en un retry infinito de Celery ni en
    una excepción que tumbe el flujo de pagos."""
    if not settings.PLANE_API_KEY:
        logger.warning('PLANE_API_KEY no configurada — se omite el issue: %s', title)
        return
    try:
        plane_client.create_issue(title, description_html=description_html, priority=priority, state_id=state_id)
    except Exception:
        logger.exception('No se pudo crear el issue en Plane: %s', title)
