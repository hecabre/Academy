import logging
from datetime import timedelta
from zoneinfo import ZoneInfo

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from courses.models import MODALITY_LIVE, Enrollment
from users.mailer_client import send_live_session_reminder

from .models import LiveSession

logger = logging.getLogger(__name__)


@shared_task
def send_live_session_reminders():
    """Barrido periódico (Celery Beat, ver `CELERY_BEAT_SCHEDULE`): busca
    sesiones en vivo que arrancan dentro de
    `LIVE_SESSION_REMINDER_LEAD_MINUTES` y todavía no tienen recordatorio
    mandado, y encola el envío. El disparo es el mismo instante absoluto
    para todos los inscritos (no depende de husos horarios) — la
    localización por país pasa en `send_live_session_reminder_emails_task`."""
    now = timezone.now()
    lead = timedelta(minutes=settings.LIVE_SESSION_REMINDER_LEAD_MINUTES)

    due_sessions = LiveSession.objects.filter(
        reminder_sent_at__isnull=True, starts_at__gt=now, starts_at__lte=now + lead,
    ).select_related('course')

    for session in due_sessions:
        send_live_session_reminder_emails_task.delay(session.id)
        session.reminder_sent_at = now
        session.save(update_fields=['reminder_sent_at'])


@shared_task
def send_live_session_reminder_emails_task(session_id):
    """Manda el correo de recordatorio a cada inscrito activo de la
    modalidad `live` de ese curso — con cuenta o invitado (los eventos de
    un solo día, justo el tipo de curso que suele tener sesión en vivo, se
    pueden comprar sin cuenta, ver `Course.is_one_day_event`). Localiza
    fecha/hora a `User.timezone` para usuarios registrados; los invitados no
    tienen ese dato, así que usan el huso de la sede (`settings.TIME_ZONE`).
    Nunca relanza: un correo que falla no debe tumbar la tarea completa,
    solo ese destinatario se queda sin recordatorio."""
    try:
        session = LiveSession.objects.select_related('course').get(pk=session_id)
    except LiveSession.DoesNotExist:
        return

    enrollments = Enrollment.objects.filter(
        course=session.course, modality=MODALITY_LIVE, status=Enrollment.STATUS_ACTIVE,
    ).select_related('user')

    for enrollment in enrollments:
        user = enrollment.user
        if user is not None:
            email = user.email
            name = user.get_full_name() or user.first_name
            tz_name = user.timezone
        else:
            email = enrollment.guest_email
            name = enrollment.guest_name or enrollment.guest_email
            tz_name = settings.TIME_ZONE

        try:
            local_start = session.starts_at.astimezone(ZoneInfo(tz_name))
        except Exception:
            logger.warning('Zona horaria inválida (%s) en inscripción %s, usando default', tz_name, enrollment.id)
            local_start = session.starts_at.astimezone(ZoneInfo(settings.TIME_ZONE))

        try:
            send_live_session_reminder(
                email=email,
                name=name,
                course_name=session.course.title,
                local_date=local_start.strftime('%d/%m/%Y'),
                local_time=local_start.strftime('%H:%M'),
                timezone_label=tz_name,
            )
        except Exception:
            logger.exception('Fallo enviando recordatorio de sesión en vivo %s a %s', session_id, email)
