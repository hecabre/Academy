import logging

import stripe
from django.db import transaction
from django.db.models import Count, DecimalField, Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from courses.enrollment_service import SoldOutError, enroll_user
from courses.models import Category, Course, Enrollment
from observability.alerts import notify_order_needs_review

from . import stripe_client
from .emails import send_order_confirmation_email
from .manual import register_manual_order
from .models import Order
from .serializers import (
    CategorySalesSerializer, CheckoutSerializer, CourseSalesSerializer, ManualOrderSerializer, OrderSerializer,
)

logger = logging.getLogger(__name__)


class CheckoutView(APIView):
    """POST /api/payments/checkout/ — inicia la compra de un curso: crea un
    `Order` en `pending` y una Stripe Checkout Session, y devuelve la URL de
    pago para redirigir al usuario. El acceso (Enrollment) se activa después,
    solo cuando el webhook confirma el pago.

    Sin sesión iniciada (`AllowAny`) solo se puede comprar un curso de un
    solo día (`Course.is_one_day_event`) — `CheckoutSerializer` es quien
    exige la cuenta para el resto de los cursos, así que este endpoint no
    necesita `IsAuthenticated`."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'checkout'

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        course = serializer.course
        modality = serializer.validated_data['modality']
        user = request.user if request.user.is_authenticated else None
        guest_email = serializer.validated_data['guest_email']
        guest_name = serializer.validated_data['guest_name']

        if self._already_has_access(user, guest_email, course):
            return Response(
                {'detail': 'Ya tienes acceso o una compra pagada para este curso.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        session = stripe_client.create_checkout_session(
            course=course, user=user, guest_email=guest_email, modality=modality,
        )

        # Doble chequeo bajo lock por curso: dos checkouts casi simultáneos
        # del mismo alumno/invitado podrían cruzar el chequeo de arriba a la
        # vez y los dos crear su Order (y cobrar). El lock serializa la
        # creación de la orden; el segundo que llegue ve la compra/inscripción
        # del primero y se rechaza antes de que Stripe cobre.
        with transaction.atomic():
            Course.objects.select_for_update().get(pk=course.pk)
            if self._already_has_access(user, guest_email, course):
                return Response(
                    {'detail': 'Ya tienes acceso o una compra pagada para este curso.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            Order.objects.create(
                user=user,
                guest_email=guest_email,
                guest_name=guest_name,
                course=course,
                modality=modality,
                amount=course.price_for(modality),
                currency='mxn',
                stripe_checkout_session_id=session.id,
            )

        return Response({'checkout_url': session.url}, status=status.HTTP_201_CREATED)

    @staticmethod
    def _already_has_access(user, guest_email, course):
        """¿El alumno (o invitado) ya tiene acceso activo o una compra pagada
        de este curso? Evita cobrar dos veces el mismo curso: la inscripción
        es idempotente, pero un segundo cobro no se reembolsa solo."""
        if user is not None:
            enrollment = Enrollment.objects.filter(user=user, course=course).first()
            paid = Order.objects.filter(user=user, course=course, status=Order.STATUS_PAID).exists()
        else:
            enrollment = Enrollment.objects.filter(
                user__isnull=True, guest_email=guest_email, course=course,
            ).first()
            paid = Order.objects.filter(
                user__isnull=True, guest_email=guest_email, course=course, status=Order.STATUS_PAID,
            ).exists()
        return (enrollment is not None and enrollment.is_active()) or paid


class StripeWebhookView(APIView):
    """POST /api/payments/webhook/ — recibe eventos de Stripe. Verifica la
    firma (`Stripe-Signature` + `STRIPE_WEBHOOK_SECRET`) antes de confiar en
    el payload: sin esto, cualquiera podría simular un
    `checkout.session.completed` y obtener acceso gratis a un curso.
    Sin autenticación JWT (Stripe no manda un token nuestro) — la firma es
    la única validación, y es intencional."""

    permission_classes = [AllowAny]
    authentication_classes = []
    # Sin parsers: la firma de Stripe se calcula sobre los bytes crudos del
    # body tal como los mandó Stripe. Si DRF llegara a parsear el JSON (p.ej.
    # por acceder a `request.data`) y luego lo reserializáramos para validar,
    # el resultado no sería byte-a-byte igual al original (distinto orden de
    # llaves, espacios, etc.) y la verificación de firma fallaría siempre.
    parser_classes = ()

    def post(self, request):
        payload = request.body  # bytes crudos, nunca `request.data`
        sig_header = request.headers.get('Stripe-Signature', '')

        try:
            event = stripe_client.construct_webhook_event(payload, sig_header)
        except (ValueError, stripe.error.SignatureVerificationError):
            return Response({'detail': 'Firma inválida.'}, status=status.HTTP_400_BAD_REQUEST)

        if event['type'] == 'checkout.session.completed':
            self._handle_checkout_completed(event['data']['object'])
        elif event['type'] in ('checkout.session.expired', 'checkout.session.async_payment_failed'):
            self._handle_checkout_failed(event['data']['object'])

        return Response({'received': True})

    def _handle_checkout_completed(self, session):
        order = Order.objects.select_related('user', 'course').filter(
            stripe_checkout_session_id=session['id'],
        ).first()
        if order is None:
            logger.warning('Webhook de Stripe para una Order desconocida: %s', session['id'])
            return
        if order.status in (Order.STATUS_PAID, Order.STATUS_NEEDS_REVIEW):
            return  # idempotencia: Stripe puede reenviar el mismo evento

        order.stripe_payment_intent_id = session.get('payment_intent') or ''
        order.paid_at = timezone.now()

        # Dos checkouts casi simultáneos del mismo alumno/invitado pueden
        # completarse ambos en Stripe aunque el checkout ya los hubiera
        # frenado en el segundo — si el primero ya se marcó como pagado,
        # este segundo cobro queda para revisión (reembolso manual) y no
        # se vuelve a inscribir a nadie.
        duplicate = Order.objects.filter(
            course=order.course, status=Order.STATUS_PAID,
        ).exclude(pk=order.pk)
        if order.user is not None:
            duplicate = duplicate.filter(user=order.user)
        else:
            duplicate = duplicate.filter(user__isnull=True, guest_email=order.guest_email)

        if duplicate.exists():
            order.status = Order.STATUS_NEEDS_REVIEW
            order.save(update_fields=['status', 'stripe_payment_intent_id', 'paid_at'])
            logger.error(
                'Orden %s duplicada de una compra ya pagada del curso %s — requiere revisión manual.',
                order.id, order.course.slug,
            )
            notify_order_needs_review(order, reason='ya había una compra pagada de este curso')
            return

        if order.course.deleted_at is not None:
            # El curso se borró (borrado suave) entre que se abrió el
            # checkout y que Stripe confirmó el pago — se archiva el
            # Product/Price al borrar (ver `archive_course_in_stripe`) pero
            # una sesión de checkout ya abierta en el navegador de alguien
            # puede completarse igual. No se inscribe a nadie a un curso que
            # ya no existe: queda para que staff decida (reembolso).
            order.status = Order.STATUS_NEEDS_REVIEW
            order.save(update_fields=['status', 'stripe_payment_intent_id', 'paid_at'])
            logger.error(
                'Orden %s pagada pero el curso %s fue borrado antes de confirmarse — requiere revisión manual.',
                order.id, order.course.slug,
            )
            notify_order_needs_review(order)
            return

        try:
            enroll_user(
                order.user, order.course, modality=order.modality,
                guest_email=order.guest_email, guest_name=order.guest_name,
            )
        except SoldOutError:
            # Ya se cobró (Stripe confirmó el pago) pero el cupo se agotó
            # entre que se inició este checkout y que se confirmó — p.ej.
            # otra compra casi simultánea por el mismo último lugar. No se
            # inscribe a nadie de más: queda para que staff decida
            # (reembolso manual, abrir un cupo extra, etc.).
            order.status = Order.STATUS_NEEDS_REVIEW
            order.save(update_fields=['status', 'stripe_payment_intent_id', 'paid_at'])
            logger.error(
                'Orden %s pagada pero sin cupo disponible (%s, modalidad %s) — requiere revisión manual.',
                order.id, order.course.slug, order.modality,
            )
            notify_order_needs_review(order)
            return

        order.status = Order.STATUS_PAID
        order.save(update_fields=['status', 'stripe_payment_intent_id', 'paid_at'])

        send_order_confirmation_email(order)

    def _handle_checkout_failed(self, session):
        Order.objects.filter(
            stripe_checkout_session_id=session['id'], status=Order.STATUS_PENDING,
        ).update(status=Order.STATUS_FAILED)


class ManualOrderView(APIView):
    """POST /api/payments/manual-orders/ — solo staff. Da de alta una compra
    pagada por fuera de Stripe (depósito/transferencia bancaria): el caso
    típico son los seminarios presenciales, donde la persona deposita y
    luego manda sus datos por su cuenta. Crea la `Order` ya pagada y activa
    la `Enrollment` sin chequear cupo (ya se pagó, se registra de todos
    modos — ver `payments.manual.register_manual_order`)."""

    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = ManualOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = register_manual_order(
            course=serializer.course,
            modality=serializer.validated_data['modality'],
            email=serializer.validated_data['email'],
            name=serializer.validated_data['name'],
            phone=serializer.validated_data['phone'],
            amount=serializer.validated_data['amount'],
            send_email=serializer.validated_data['send_email'],
        )

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class SalesAnalyticsView(APIView):
    """GET /api/payments/analytics/ — cuántas veces se compró cada curso y
    cada categoría, y cuánto han generado (solo cuenta órdenes pagadas).
    Solo staff — es el "análisis de cursos" para decisiones de negocio, no
    algo que vea un alumno. Ambos desgloses vienen ordenados de más a menos
    vendido, para ver directo el top."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        course_rows = self._course_sales()
        category_rows = self._category_sales()

        return Response({
            'courses': CourseSalesSerializer(course_rows, many=True).data,
            'categories': CategorySalesSerializer(category_rows, many=True).data,
            'total_purchases': sum(row['purchases'] for row in course_rows),
            'total_revenue': sum(row['revenue'] for row in course_rows),
        })

    def _course_sales(self):
        paid = Q(orders__status=Order.STATUS_PAID)
        rows = (
            Course.objects.annotate(
                purchases=Count('orders', filter=paid),
                revenue=Coalesce(
                    Sum('orders__amount', filter=paid),
                    0,
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                ),
            )
            .order_by('-purchases')
            .values('id', 'slug', 'title', 'purchases', 'revenue')
        )
        return [
            {
                'course_id': row['id'],
                'course_slug': row['slug'],
                'title': row['title'],
                'purchases': row['purchases'],
                'revenue': row['revenue'],
            }
            for row in rows
        ]

    def _category_sales(self):
        """Una compra cuenta para cada categoría del curso comprado — un
        curso con dos categorías (ej. "Google Ads" y "Marketing") suma en
        ambas, no se reparte entre ellas."""
        paid = Q(courses__orders__status=Order.STATUS_PAID)
        rows = (
            Category.objects.annotate(
                purchases=Count('courses__orders', filter=paid),
                revenue=Coalesce(
                    Sum('courses__orders__amount', filter=paid),
                    0,
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                ),
            )
            .order_by('-purchases')
            .values('id', 'slug', 'name', 'purchases', 'revenue')
        )
        return [
            {
                'category_id': row['id'],
                'category_slug': row['slug'],
                'name': row['name'],
                'purchases': row['purchases'],
                'revenue': row['revenue'],
            }
            for row in rows
        ]
