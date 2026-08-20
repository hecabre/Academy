import requests
from django.conf import settings

# Columna/estado de Plane donde caen los issues de alertas (todas entran al
# mismo estado — es la prioridad la que distingue qué tan urgente es, ver
# `priority`). Es un id fijo del proyecto de alertas
DEFAULT_STATE_ID = '3a0018af-32ca-47f0-a113-3b81508432ec'


def create_issue(title, description_html='', priority='urgent', state_id=None):
    """Crea un issue en Plane (gestor de tareas open-source de Jira que usa
    el equipo) vía su API REST, para que algo que requiere supervisión
    manual (un pago sin cupo, un reembolso, etc.) quede como una tarea
    accionable en vez de solo una línea en un log.

    `state_id` es el id de la columna/estado de destino en Plane — si no se
    pasa, usa `DEFAULT_STATE_ID`. `priority` es uno de los valores que
    acepta Plane (`urgent`, `high`, `medium`, `low`, `none`).

    Lanza si Plane responde con error — el llamador (`observability.tasks`)
    decide cómo manejarlo, normalmente solo logueando: una alerta caída no
    debe romper el flujo que la disparó.
    """
    url = (
        f'{settings.PLANE_BASE_URL.rstrip("/")}/api/v1/workspaces/'
        f'{settings.PLANE_WORKSPACE_SLUG}/projects/{settings.PLANE_PROJECT_ID}/issues/'
    )
    payload = {
        'name': title,
        'state_id': state_id or DEFAULT_STATE_ID,
        'priority': priority,
    }
    if description_html:
        payload['description_html'] = description_html

    response = requests.post(
        url,
        json=payload,
        headers={'X-API-KEY': settings.PLANE_API_KEY, 'Content-Type': 'application/json'},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()
