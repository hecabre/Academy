import logging

from observability.alerts import notify_sale_email_failed
from uploads import r2_client
from uploads.models import Upload
from users.mailer_client import send_sale_course_email

from .models import Order

logger = logging.getLogger(__name__)

FALLBACK_EMAIL_IMAGE = 'https://academy.dentarios.com.mx/assets/images/logo/dentarios_academy.png'

PAYMENT_METHOD_LABELS = {
    Order.PAYMENT_METHOD_CARD: 'Tarjeta',
    Order.PAYMENT_METHOD_MANUAL: 'Depósito/transferencia',
}


def _course_thumbnail_url(course):
    """URL pública del thumbnail del curso para el correo de venta (la
    plantilla exige una imagen no vacía), o el logo por defecto si el curso
    no tiene una o no es pública."""
    thumbnail = course.thumbnail
    if thumbnail and thumbnail.status == Upload.STATUS_CONFIRMED and thumbnail.visibility == Upload.VISIBILITY_PUBLIC:
        return r2_client.public_url_for(thumbnail.key)
    return FALLBACK_EMAIL_IMAGE


def send_order_confirmation_email(order):
    """Manda el correo de "venta confirmada" para `order` (comprada por
    Stripe o registrada manualmente por un depósito). Nunca revienta al
    llamador: si falla, se registra y se avisa por Plane — la orden ya está
    pagada/inscrita, perder el correo no debe bloquear ese flujo."""
    if order.user:
        email = order.user.email
        name = f'{order.user.first_name} {order.user.last_name}'.strip() or order.user.email
    else:
        email = order.guest_email
        name = order.guest_name or order.guest_email

    try:
        send_sale_course_email(
            email=email,
            name=name,
            courses=[{
                'name': order.course.title,
                'image': _course_thumbnail_url(order.course),
                'price': str(order.amount),
            }],
            total=str(order.amount),
            payment_method=PAYMENT_METHOD_LABELS.get(order.payment_method, 'Tarjeta'),
        )
    except Exception as exc:
        logger.exception('Fallo enviando el correo de venta para la orden %s', order.id)
        notify_sale_email_failed(order, exc)
