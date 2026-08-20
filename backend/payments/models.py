from django.conf import settings
from django.db import models

from courses.models import MODALITY_CHOICES, MODALITY_STANDARD, Course


class Order(models.Model):
    """Un intento de compra de un curso vía Stripe Checkout. Se crea en
    `pending` al abrir el checkout; solo el webhook de Stripe (firma
    verificada) la mueve a `paid`/`failed`/`needs_review` — el endpoint de
    checkout nunca marca una orden como pagada por su cuenta."""

    STATUS_PENDING = 'pending'
    STATUS_PAID = 'paid'
    STATUS_FAILED = 'failed'
    # El pago se confirmó pero ya no había cupo (dos compras casi
    # simultáneas por el último lugar) — no se crea la inscripción, queda
    # para que Omar decida (reembolso manual, cupo extra, etc.). Ver
    # payments.views.StripeWebhookView._handle_checkout_completed.
    STATUS_NEEDS_REVIEW = 'needs_review'
    STATUS_CHOICES = (
        (STATUS_PENDING, 'Pendiente'),
        (STATUS_PAID, 'Pagada'),
        (STATUS_FAILED, 'Fallida'),
        (STATUS_NEEDS_REVIEW, 'Requiere revisión (pagada sin cupo)'),
    )

    PAYMENT_METHOD_CARD = 'card'
    PAYMENT_METHOD_MANUAL = 'manual'
    PAYMENT_METHOD_CHOICES = (
        (PAYMENT_METHOD_CARD, 'Tarjeta (Stripe)'),
        (PAYMENT_METHOD_MANUAL, 'Depósito/transferencia (registro manual)'),
    )

    # Nulo para compras de invitado (cursos de un solo día,
    # Course.is_one_day_event) — quedan identificadas por guest_email.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name='orders',
    )
    guest_email = models.EmailField(blank=True, default='')
    guest_name = models.CharField(max_length=200, blank=True, default='')
    guest_phone = models.CharField(max_length=20, blank=True, default='')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='orders')
    modality = models.CharField(max_length=10, choices=MODALITY_CHOICES, default=MODALITY_STANDARD)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='mxn')
    status = models.CharField(max_length=13, choices=STATUS_CHOICES, default=STATUS_PENDING)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHOD_CHOICES, default=PAYMENT_METHOD_CARD)
    # Para pagos por Stripe es el id real de la sesión. Para inscripciones
    # manuales (depósito bancario, ver payments.manual.register_manual_order)
    # no hay sesión de Stripe, así que se genera un id sintético único
    # (prefijo "manual_") solo para satisfacer esta columna `unique`.
    stripe_checkout_session_id = models.CharField(max_length=255, unique=True)
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(user__isnull=False) | ~models.Q(guest_email=''),
                name='order_has_user_or_guest_email',
            ),
        ]

    def __str__(self):
        who = self.user.email if self.user else f'invitado:{self.guest_email}'
        return f'{who} — {self.course.title} ({self.status})'
