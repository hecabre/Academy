from rest_framework import serializers

from .models import Category, Course, Enrollment, Lesson, Material, Module


class CategoryAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class CourseAdminSerializer(serializers.ModelSerializer):
    """CRUD completo de un curso para un panel de administración propio (no
    el /admin/ de Django). Los campos de Stripe son de solo lectura: se
    llenan solos al sincronizar (ver `courses.admin_views`), igual que en
    `CourseAdmin.readonly_fields` — nunca se reciben del cliente."""

    class Meta:
        model = Course
        fields = (
            'id', 'title', 'slug', 'short_description', 'description', 'thumbnail',
            'categories', 'level', 'price',
            'stripe_product_id', 'stripe_price_id', 'stripe_synced_price',
            'is_presential', 'presential_price', 'presential_capacity',
            'location', 'location_link',
            'stripe_presential_price_id', 'stripe_synced_presential_price',
            'is_live', 'live_price', 'live_capacity',
            'stripe_live_price_id', 'stripe_synced_live_price',
            'is_one_day_event', 'status', 'created_at', 'updated_at', 'deleted_at',
        )
        read_only_fields = (
            'id', 'stripe_product_id', 'stripe_price_id', 'stripe_synced_price',
            'stripe_presential_price_id', 'stripe_synced_presential_price',
            'stripe_live_price_id', 'stripe_synced_live_price',
            'created_at', 'updated_at', 'deleted_at',
        )

    def validate(self, attrs):
        # Mismas reglas que Course.clean() — el serializer no pasa por
        # full_clean() automáticamente, así que hay que repetirlas aquí.
        is_presential = attrs.get('is_presential', getattr(self.instance, 'is_presential', False))
        presential_price = attrs.get('presential_price', getattr(self.instance, 'presential_price', None))
        presential_capacity = attrs.get('presential_capacity', getattr(self.instance, 'presential_capacity', None))
        if is_presential and (presential_price is None or presential_capacity is None):
            raise serializers.ValidationError('Un curso presencial necesita precio y cupo.')

        is_live = attrs.get('is_live', getattr(self.instance, 'is_live', False))
        live_price = attrs.get('live_price', getattr(self.instance, 'live_price', None))
        live_capacity = attrs.get('live_capacity', getattr(self.instance, 'live_capacity', None))
        if is_live and (live_price is None or live_capacity is None):
            raise serializers.ValidationError('Un curso en vivo necesita precio y cupo.')

        return attrs


class ModuleAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = ('id', 'course', 'title', 'order')


class LessonAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ('id', 'module', 'title', 'order', 'video')


class MaterialAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = ('id', 'course', 'lesson', 'title', 'file', 'order')

    def validate(self, attrs):
        course = attrs.get('course', getattr(self.instance, 'course', None))
        lesson = attrs.get('lesson', getattr(self.instance, 'lesson', None))
        if not course and not lesson:
            raise serializers.ValidationError('Debes indicar course o lesson.')
        if course and lesson:
            raise serializers.ValidationError('Indica solo uno: course o lesson.')
        return attrs


class EnrollmentAdminSerializer(serializers.ModelSerializer):
    """Solo permite editar `status`/`expires_at` (p.ej. revocar acceso) —
    para crear una inscripción se sigue usando `AdminEnrollView`, que además
    valida cupo disponible y envía el correo de acceso concedido."""

    class Meta:
        model = Enrollment
        fields = (
            'id', 'user', 'guest_email', 'guest_name', 'guest_phone', 'course',
            'modality', 'status', 'enrolled_at', 'expires_at',
        )
        read_only_fields = (
            'id', 'user', 'guest_email', 'guest_name', 'guest_phone',
            'course', 'modality', 'enrolled_at',
        )
