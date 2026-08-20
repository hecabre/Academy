from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from .emails import send_access_expiring_notification, send_course_content_updated_notification
from .models import Enrollment

# Cuántos días antes del vencimiento se avisa — dos avisos, uno temprano y
# uno de último momento (decisión del cliente).
ACCESS_EXPIRING_LEAD_DAYS = (7, 1)


@shared_task
def send_course_updated_notifications_task(course_id, change_summary):
    """Avisa a cada inscrito activo de `course_id` (con cuenta o invitado)
    que hubo un cambio de contenido (video reemplazado, lección o material
    nuevo) — se encola desde `courses.signals` al guardar `Lesson`/`Material`.
    Un correo que falla no detiene a los demás (ver `courses.emails`)."""
    enrollments = Enrollment.objects.filter(
        course_id=course_id, status=Enrollment.STATUS_ACTIVE,
    ).select_related('user', 'course')

    for enrollment in enrollments:
        send_course_content_updated_notification(enrollment, change_summary)


@shared_task
def send_access_expiring_reminders():
    """Barrido periódico (Celery Beat): busca inscripciones activas con
    `expires_at` seteado que entran en la ventana de 7 o 1 día antes de
    vencer y todavía no recibieron ese aviso, y encola el envío — mismo
    patrón que `live_sessions.tasks.send_live_session_reminders` (se marca
    el aviso como mandado antes de encolar, para no reenviarlo en la
    siguiente pasada aunque la tarea tarde en correr)."""
    now = timezone.now()

    for days_left in ACCESS_EXPIRING_LEAD_DAYS:
        field = f'expiry_notice_{days_left}d_sent_at'
        window_end = now + timedelta(days=days_left)

        due = Enrollment.objects.filter(
            status=Enrollment.STATUS_ACTIVE,
            expires_at__isnull=False,
            expires_at__gt=now,
            expires_at__lte=window_end,
            **{f'{field}__isnull': True},
        )

        for enrollment in due:
            send_access_expiring_notification_task.delay(enrollment.id, days_left)
            setattr(enrollment, field, now)
            enrollment.save(update_fields=[field])


@shared_task
def send_access_expiring_notification_task(enrollment_id, days_left):
    try:
        enrollment = Enrollment.objects.select_related('user', 'course').get(pk=enrollment_id)
    except Enrollment.DoesNotExist:
        return
    send_access_expiring_notification(enrollment, days_left)
