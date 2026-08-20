from rest_framework import serializers

from courses.models import MODALITY_CHOICES, MODALITY_LIVE, MODALITY_PRESENTIAL, MODALITY_STANDARD, Course
from .models import Order


class CheckoutSerializer(serializers.Serializer):
    """Body de POST /api/payments/checkout/. Solo se puede comprar un curso
    publicado — un borrador no tiene por qué ser comprable.

    Sin sesión iniciada, solo se puede comprar un curso de un solo día
    (`Course.is_one_day_event`), y hace falta `guest_email`/`guest_name` —
    el resto de los cursos siguen requiriendo cuenta."""

    course_slug = serializers.SlugField()
    modality = serializers.ChoiceField(choices=MODALITY_CHOICES, default=MODALITY_STANDARD)
    guest_email = serializers.EmailField(required=False, allow_blank=True, default='')
    guest_name = serializers.CharField(required=False, allow_blank=True, max_length=200, default='')

    def validate_course_slug(self, value):
        try:
            self.course = Course.objects.get(slug=value, status=Course.STATUS_PUBLISHED, deleted_at__isnull=True)
        except Course.DoesNotExist:
            raise serializers.ValidationError('No existe un curso publicado con ese slug.')
        return value

    def validate(self, attrs):
        course = self.course
        modality = attrs['modality']
        request = self.context['request']
        is_guest = not (request.user and request.user.is_authenticated)

        if is_guest:
            if not course.is_one_day_event:
                raise serializers.ValidationError('Debes iniciar sesión para comprar este curso.')
            if not attrs.get('guest_email') or not attrs.get('guest_name'):
                raise serializers.ValidationError('Indica tu nombre y correo para comprar sin cuenta.')

        if modality == MODALITY_PRESENTIAL and not course.is_presential:
            raise serializers.ValidationError('Este curso no tiene modalidad presencial.')
        if modality == MODALITY_LIVE and not course.is_live:
            raise serializers.ValidationError('Este curso no tiene modalidad en vivo.')

        # Chequeo informativo, no atómico — evita que alguien inicie un
        # checkout obviamente agotado. El chequeo que realmente previene
        # sobreventa corre de forma atómica al confirmarse el pago, ver
        # courses.enrollment_service.enroll_user.
        seats = course.available_seats(modality)
        if seats is not None and seats <= 0:
            raise serializers.ValidationError('Ya no hay cupos disponibles para esta modalidad.')

        return attrs


class ManualOrderSerializer(serializers.Serializer):
    """Body de POST /api/payments/manual-orders/ (solo staff) — da de alta
    una compra pagada por fuera de Stripe (depósito/transferencia), el caso
    típico son los seminarios presenciales que se cobran así y luego mandan
    sus datos. Ver `payments.manual.register_manual_order`."""

    course_slug = serializers.SlugField()
    modality = serializers.ChoiceField(choices=MODALITY_CHOICES, default=MODALITY_STANDARD)
    email = serializers.EmailField()
    name = serializers.CharField(max_length=200)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True, default=None)
    send_email = serializers.BooleanField(default=True)

    def validate_course_slug(self, value):
        try:
            self.course = Course.objects.get(slug=value, status=Course.STATUS_PUBLISHED, deleted_at__isnull=True)
        except Course.DoesNotExist:
            raise serializers.ValidationError('No existe un curso publicado con ese slug.')
        return value

    def validate(self, attrs):
        course = self.course
        modality = attrs['modality']

        if modality == MODALITY_PRESENTIAL and not course.is_presential:
            raise serializers.ValidationError('Este curso no tiene modalidad presencial.')
        if modality == MODALITY_LIVE and not course.is_live:
            raise serializers.ValidationError('Este curso no tiene modalidad en vivo.')

        return attrs


class OrderSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)

    class Meta:
        model = Order
        fields = (
            'id', 'user', 'guest_email', 'guest_name', 'guest_phone', 'course', 'course_title', 'modality',
            'amount', 'currency', 'status', 'payment_method', 'created_at', 'paid_at',
        )
        read_only_fields = fields


class CourseSalesSerializer(serializers.Serializer):
    """Fila del reporte de ventas por curso (solo admin, ver `AnalyticsView`)."""

    course_id = serializers.IntegerField()
    course_slug = serializers.CharField()
    title = serializers.CharField()
    purchases = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=12, decimal_places=2)


class CategorySalesSerializer(serializers.Serializer):
    """Fila del reporte de ventas por categoría (solo admin, ver
    `SalesAnalyticsView`). Una compra cuenta para cada categoría del curso
    comprado — un curso con dos categorías suma en ambas."""

    category_id = serializers.IntegerField()
    category_slug = serializers.CharField()
    name = serializers.CharField()
    purchases = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
