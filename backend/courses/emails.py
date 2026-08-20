import logging

from users.mailer_client import send_access_expiring_email, send_access_granted_email, send_course_updated_email

logger = logging.getLogger(__name__)


def _recipient(enrollment):
    """Usuario registrado o invitado (cursos de un solo día, `Course.is_one_day_event`)."""
    if enrollment.user is not None:
        return enrollment.user.email, enrollment.user.get_full_name() or enrollment.user.first_name
    return enrollment.guest_email, enrollment.guest_name or enrollment.guest_email


def send_access_granted_notification(enrollment):
    """Avisa que el acceso ya está habilitado — cubre el alta manual sin
    pago (cortesías, `AdminEnrollView`). La compra pagada no pasa por acá:
    ya manda su propio correo de confirmación (`payments.emails`)."""
    email, name = _recipient(enrollment)
    try:
        send_access_granted_email(
            email=email, name=name, course_name=enrollment.course.title, modality=enrollment.modality,
        )
    except Exception:
        logger.exception('Fallo enviando el correo de acceso habilitado (inscripción %s)', enrollment.id)


def send_course_content_updated_notification(enrollment, change_summary):
    email, name = _recipient(enrollment)
    try:
        send_course_updated_email(
            email=email, name=name, course_name=enrollment.course.title, change_summary=change_summary,
        )
    except Exception:
        logger.exception('Fallo enviando el aviso de actualización de curso (inscripción %s)', enrollment.id)


def send_access_expiring_notification(enrollment, days_left):
    email, name = _recipient(enrollment)
    try:
        send_access_expiring_email(
            email=email, name=name, course_name=enrollment.course.title,
            expires_at=enrollment.expires_at.strftime('%d/%m/%Y'), days_left=days_left,
        )
    except Exception:
        logger.exception('Fallo enviando el aviso de vencimiento de acceso (inscripción %s)', enrollment.id)
