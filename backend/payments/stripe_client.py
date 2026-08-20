import stripe
from django.conf import settings

from courses.models import MODALITY_LIVE, MODALITY_PRESENTIAL, MODALITY_STANDARD, Course

stripe.api_key = settings.STRIPE_SECRET_KEY

# (campo de precio, campo del price id, campo del "último precio sincronizado")
# por modalidad — un curso puede tener hasta 3 Price distintos bajo el mismo
# Product de Stripe (uno por modalidad activa).
_MODALITY_FIELDS = {
    MODALITY_STANDARD: ('price', 'stripe_price_id', 'stripe_synced_price'),
    MODALITY_PRESENTIAL: ('presential_price', 'stripe_presential_price_id', 'stripe_synced_presential_price'),
    MODALITY_LIVE: ('live_price', 'stripe_live_price_id', 'stripe_synced_live_price'),
}


def _active_modalities(course):
    modalities = [MODALITY_STANDARD]
    if course.is_presential:
        modalities.append(MODALITY_PRESENTIAL)
    if course.is_live:
        modalities.append(MODALITY_LIVE)
    return modalities


def _sync_price(course, product_id, modality):
    """Sincroniza el Price de una sola modalidad. No-op si el monto no
    cambió desde la última sincronización (evita llamar a Stripe y generar
    un Price nuevo en cada checkout)."""
    price_field, price_id_field, synced_field = _MODALITY_FIELDS[modality]
    amount = getattr(course, price_field)
    if amount is None:
        return

    current_price_id = getattr(course, price_id_field)
    synced_amount = getattr(course, synced_field)
    if current_price_id and synced_amount == amount:
        return

    price = stripe.Price.create(
        product=product_id,
        currency='mxn',
        unit_amount=int(amount * 100),
        nickname=modality,
        metadata={'course_id': str(course.id), 'course_slug': course.slug, 'modality': modality},
    )
    if modality == MODALITY_STANDARD:
        stripe.Product.modify(product_id, default_price=price.id)

    if current_price_id:
        # Los Price de Stripe son inmutables: en vez de "editar" el monto
        # viejo, se archiva (deja de aceptar checkouts nuevos, pero las
        # compras ya hechas con ese id siguen siendo válidas) y se crea uno
        # nuevo con el monto actual.
        stripe.Price.modify(current_price_id, active=False)

    Course.objects.filter(pk=course.pk).update(**{price_id_field: price.id, synced_field: amount})
    setattr(course, price_id_field, price.id)
    setattr(course, synced_field, amount)


def sync_course_to_stripe(course):
    """Crea o actualiza el Product de Stripe de este curso y, para cada
    modalidad activa (standard siempre; presencial/en vivo si están
    habilitadas), su Price correspondiente — todos bajo el mismo Product,
    distinguidos por `nickname`/metadata.

    El checkout siempre manda el `price` id ya sincronizado (ver
    `create_checkout_session`), nunca arma el monto a mano, así el precio
    cobrado no puede desincronizarse del que se muestra en el catálogo.

    El tipo de cambio a otras monedas lo resuelve Stripe automáticamente
    (conversión de la red de la tarjeta / Adaptive Pricing); el precio base
    que sincronizamos siempre es en MXN.
    """
    if course.stripe_product_id:
        product = stripe.Product.modify(course.stripe_product_id, name=course.title)
    else:
        product = stripe.Product.create(
            name=course.title,
            metadata={'course_id': str(course.id), 'course_slug': course.slug},
        )
        Course.objects.filter(pk=course.pk).update(stripe_product_id=product.id)
        course.stripe_product_id = product.id

    for modality in _active_modalities(course):
        _sync_price(course, product.id, modality)


def archive_course_in_stripe(course):
    """Desactiva el Product y todos los Price de Stripe de este curso —
    llamado al hacer soft-delete (ver `Course.soft_delete`/
    `CourseDetailView.delete`). Sin esto, un link de checkout ya generado
    (compartido, guardado, en un carrito abandonado) seguiría cobrando un
    curso que ya no existe en el catálogo. No revierte nada de lo ya
    comprado — `active=False` solo bloquea *nuevos* checkouts."""
    if course.stripe_product_id:
        stripe.Product.modify(course.stripe_product_id, active=False)

    for _, price_id_field, _ in _MODALITY_FIELDS.values():
        price_id = getattr(course, price_id_field)
        if price_id:
            stripe.Price.modify(price_id, active=False)


def create_checkout_session(course, user=None, guest_email='', modality=MODALITY_STANDARD):
    """Crea una Stripe Checkout Session de un solo curso, modo `payment`
    (cobro único, no suscripción). Sincroniza el Price de la modalidad
    justo antes (no-op si ya está al día, ver `sync_course_to_stripe`) y
    manda solo el `price` id — nunca arma el monto en el momento del
    checkout.

    `user=None` + `guest_email` es el caso de un curso de un solo día
    comprado sin cuenta (ver `Course.is_one_day_event`)."""
    sync_course_to_stripe(course)

    email = user.email if user else guest_email
    metadata = {'course_id': str(course.id), 'course_slug': course.slug, 'modality': modality}

    kwargs = {}
    if user:
        kwargs['client_reference_id'] = str(user.id)
        metadata['user_id'] = str(user.id)

    return stripe.checkout.Session.create(
        mode='payment',
        payment_method_types=['card'],
        customer_email=email,
        line_items=[{'price': course.stripe_price_id_for(modality), 'quantity': 1}],
        metadata=metadata,
        success_url=settings.STRIPE_CHECKOUT_SUCCESS_URL,
        cancel_url=settings.STRIPE_CHECKOUT_CANCEL_URL,
        **kwargs,
    )


def construct_webhook_event(payload, sig_header):
    """Verifica que el evento venga realmente de Stripe (firma HMAC contra
    STRIPE_WEBHOOK_SECRET) — lanza si el payload fue alterado o la firma no
    corresponde. Sin esto, cualquiera podría simular un pago exitoso."""
    return stripe.Webhook.construct_event(payload, sig_header, settings.STRIPE_WEBHOOK_SECRET)
