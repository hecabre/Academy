from .tasks import create_plane_issue_task


def _buyer_identity(order):
    """`order.user` es nulo en compras de invitado (cursos de un solo día,
    ver `Course.is_one_day_event`) — en ese caso se identifica por
    `guest_email`."""
    return order.user.email if order.user else f'{order.guest_email} (invitado)'


def notify_order_needs_review(order, reason='ya no había cupo disponible'):
    """Un pago se confirmó pero ya no había cupo disponible (dos compras
    casi simultáneas por el último lugar, ver
    `courses.enrollment_service.enroll_user`) — nadie quedó inscrito de
    más, pero alguien tiene que decidir qué hacer con ese cobro (reembolso
    manual o abrir un cupo extra). `reason` permite describir otros motivos
    (p.ej. una compra duplicada del mismo curso)."""
    create_plane_issue_task.delay(
        title=f'Pago sin cupo disponible — Order #{order.id} ({order.course.slug})',
        description_html=(
            f'<p>El comprador <strong>{_buyer_identity(order)}</strong> pagó el curso '
            f'<strong>{order.course.title}</strong> (modalidad: {order.modality}) pero {reason} '
            f'cuando se confirmó el pago.</p>'
            f'<p>Monto: {order.amount} {order.currency.upper()}<br>'
            f'Stripe payment intent: {order.stripe_payment_intent_id or "—"}</p>'
            f'<p>Acción requerida: reembolsar el pago desde Stripe o abrir un cupo extra y activar '
            f'la inscripción manualmente desde /admin/.</p>'
        ),
        priority='urgent',
    )


def notify_sale_email_failed(order, error):
    """La compra se procesó bien (el usuario ya quedó inscrito) pero el
    correo de confirmación falló al enviarse — el cliente pagó sin
    enterarse por correo."""
    create_plane_issue_task.delay(
        title=f'Falló el correo de confirmación de compra — Order #{order.id}',
        description_html=(
            f'<p>La compra de <strong>{_buyer_identity(order)}</strong> del curso '
            f'<strong>{order.course.title}</strong> se procesó correctamente (ya está inscrito), pero '
            f'el correo de confirmación (sale-course) falló al enviarse.</p>'
            f'<p>Error: {error}</p>'
        ),
        priority='medium',
    )
