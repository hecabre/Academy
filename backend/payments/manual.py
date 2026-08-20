import uuid

from django.db import transaction
from django.utils import timezone

from courses.enrollment_service import enroll_user

from .emails import send_order_confirmation_email
from .models import Order


def register_manual_order(course, modality, email, name, phone='', amount=None, send_email=True):
    """Registra una compra pagada por fuera de Stripe (depósito/transferencia
    bancaria) — el caso típico son los seminarios presenciales: la persona
    deposita y luego manda sus datos, así que staff la da de alta a mano
    desde el admin en vez de pasar por el checkout normal.

    Ya se depositó/pagó antes de pedir este alta, así que el cupo del curso
    no aplica aquí — se inscribe sin importar si la modalidad ya está llena
    (`enroll_user(..., bypass_capacity=True)`).

    Siempre queda como invitado (`guest_email`/`guest_name`/`guest_phone`),
    nunca ligado ni convertido en cuenta de usuario — aunque el correo
    coincida con una cuenta existente, esta alta no la usa. Es solo el
    registro de que alguien pagó y tiene acceso, con sus datos de contacto
    a mano.
    """
    email = email.strip().lower()

    with transaction.atomic():
        order = Order.objects.create(
            user=None,
            guest_email=email,
            guest_name=name,
            guest_phone=phone,
            course=course,
            modality=modality,
            amount=amount if amount is not None else course.price_for(modality),
            currency='mxn',
            status=Order.STATUS_PAID,
            payment_method=Order.PAYMENT_METHOD_MANUAL,
            stripe_checkout_session_id=f'manual_{uuid.uuid4()}',
            paid_at=timezone.now(),
        )
        enroll_user(
            None, course, modality=modality,
            guest_email=email, guest_name=name, guest_phone=phone,
            bypass_capacity=True,
        )

    if send_email:
        send_order_confirmation_email(order)

    return order
