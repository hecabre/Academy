from rest_framework import serializers

from uploads import r2_client
from uploads.models import Upload

from .enrollment_service import SoldOutError, enroll_user
from .models import (
    MODALITY_CHOICES,
    MODALITY_LIVE,
    MODALITY_PRESENTIAL,
    MODALITY_STANDARD,
    Category,
    Course,
    Lesson,
    Material,
    Module,
)
from .permissions import user_is_enrolled


def _upload_public_url(upload):
    """URL pública del Upload si aplica; None si no hay archivo, no está
    confirmado, o es privado (nunca se expone una URL fija de algo privado)."""
    if upload and upload.status == Upload.STATUS_CONFIRMED and upload.visibility == Upload.VISIBILITY_PUBLIC:
        return r2_client.public_url_for(upload.key)
    return None


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class CourseFilterSerializer(serializers.Serializer):
    """Valida los query params de GET /api/courses/ (`?category=`/`?level=`)
    — sin esto, un `level` mal escrito filtraba en silencio a un catálogo
    vacío en vez de avisar con un 400 claro."""

    category = serializers.SlugField(required=False, allow_blank=True)
    level = serializers.ChoiceField(choices=Course.LEVEL_CHOICES, required=False, allow_blank=True)


class CourseListSerializer(serializers.ModelSerializer):
    """Fila del catálogo público de cursos (sin temario ni descripción larga)."""

    thumbnail_url = serializers.SerializerMethodField()
    categories = CategorySerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = (
            'id', 'slug', 'title', 'short_description', 'thumbnail_url',
            'categories', 'level', 'price', 'status',
            'is_presential', 'presential_price', 'is_live', 'live_price',
            'is_one_day_event',
        )

    def get_thumbnail_url(self, obj):
        return _upload_public_url(obj.thumbnail)


class MaterialSerializer(serializers.ModelSerializer):
    """No incluye la URL de descarga (puede ser privada) — se pide aparte en
    `MaterialDownloadView`, que valida inscripción antes de generarla."""

    class Meta:
        model = Material
        fields = ('id', 'title', 'order')


class LessonSerializer(serializers.ModelSerializer):
    """Nunca expone la key/id del Upload de video directamente — la URL de
    reproducción se pide aparte en `LessonVideoView`, que sí valida inscripción."""

    has_video = serializers.SerializerMethodField()
    completed = serializers.SerializerMethodField()
    materials = MaterialSerializer(many=True, read_only=True)

    class Meta:
        model = Lesson
        fields = ('id', 'title', 'order', 'has_video', 'completed', 'materials')

    def get_has_video(self, obj):
        return obj.video_id is not None and obj.video.status == Upload.STATUS_CONFIRMED

    def get_completed(self, obj):
        """Progreso del usuario autenticado (siempre False para anónimos).
        Lee `user_progress` (prefetch filtrado al usuario actual, ver
        `CourseDetailView.get_queryset`) en vez de consultar por lección —
        una query por lección en un temario de N lecciones sería N+1."""
        user = self.context['request'].user
        if not user.is_authenticated:
            return False
        return any(p.completed_at is not None for p in getattr(obj, 'user_progress', []))


class ModuleSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        model = Module
        fields = ('id', 'title', 'order', 'lessons')


class CourseDetailSerializer(serializers.ModelSerializer):
    """Página de presentación de un curso: temario completo + si el usuario
    actual ya está inscrito."""

    thumbnail_url = serializers.SerializerMethodField()
    categories = CategorySerializer(many=True, read_only=True)
    modules = ModuleSerializer(many=True, read_only=True)
    materials = MaterialSerializer(many=True, read_only=True)
    is_enrolled = serializers.SerializerMethodField()
    presential_seats_available = serializers.SerializerMethodField()
    live_seats_available = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = (
            'id', 'slug', 'title', 'short_description', 'description',
            'thumbnail_url', 'categories', 'level', 'price', 'status',
            'is_presential', 'presential_price', 'presential_seats_available',
            'location', 'location_link',
            'is_live', 'live_price', 'live_seats_available',
            'is_one_day_event', 'modules', 'materials', 'is_enrolled',
        )

    def get_thumbnail_url(self, obj):
        return _upload_public_url(obj.thumbnail)

    def get_is_enrolled(self, obj):
        return user_is_enrolled(self.context['request'].user, obj)

    def get_presential_seats_available(self, obj):
        """Solo informativo (no atómico) — es un objeto único (no una
        lista), así que no reintroduce el N+1 que se corrigió en el
        catálogo. El chequeo que realmente previene sobreventa vive en
        `enrollment_service.enroll_user`, no aquí."""
        return obj.available_seats(MODALITY_PRESENTIAL) if obj.is_presential else None

    def get_live_seats_available(self, obj):
        return obj.available_seats(MODALITY_LIVE) if obj.is_live else None


class AdminEnrollSerializer(serializers.Serializer):
    """Inscripción manual por admin (email + slug del curso) — cubre el caso
    de activar acceso a mano tras una transferencia bancaria."""

    email = serializers.EmailField()
    course_slug = serializers.SlugField()
    modality = serializers.ChoiceField(choices=MODALITY_CHOICES, default=MODALITY_STANDARD)

    def validate(self, attrs):
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            attrs['user'] = User.objects.get(email__iexact=attrs['email'])
        except User.DoesNotExist:
            raise serializers.ValidationError('No existe una cuenta con ese correo.')

        try:
            course = Course.objects.get(slug=attrs['course_slug'], deleted_at__isnull=True)
        except Course.DoesNotExist:
            raise serializers.ValidationError('No existe un curso con ese slug.')

        if attrs['modality'] == MODALITY_PRESENTIAL and not course.is_presential:
            raise serializers.ValidationError('Este curso no tiene modalidad presencial.')
        if attrs['modality'] == MODALITY_LIVE and not course.is_live:
            raise serializers.ValidationError('Este curso no tiene modalidad en vivo.')

        attrs['course'] = course
        return attrs

    def save(self, **kwargs):
        """Idempotente: si ya existía la inscripción, la reactiva (status=active,
        sin fecha de expiración) en vez de duplicarla. El cupo se verifica de
        forma atómica en `enroll_user` — inscribir manualmente también puede
        chocar con una compra concurrente por el último lugar."""
        try:
            return enroll_user(
                self.validated_data['user'], self.validated_data['course'], modality=self.validated_data['modality'],
            )
        except SoldOutError as exc:
            raise serializers.ValidationError(str(exc))


class MaterialCreateSerializer(serializers.Serializer):
    """Anexa un Upload ya confirmado como material de un curso completo o de
    una lección puntual (exactamente uno de los dos, no ambos)."""

    upload_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200)
    order = serializers.IntegerField(default=0)
    course_slug = serializers.SlugField(required=False, allow_null=True)
    lesson_id = serializers.IntegerField(required=False, allow_null=True)

    def validate(self, attrs):
        course_slug = attrs.get('course_slug')
        lesson_id = attrs.get('lesson_id')

        if not course_slug and not lesson_id:
            raise serializers.ValidationError('Debes indicar course_slug o lesson_id.')
        if course_slug and lesson_id:
            raise serializers.ValidationError('Indica solo uno: course_slug o lesson_id.')

        try:
            attrs['upload'] = Upload.objects.get(pk=attrs['upload_id'], status=Upload.STATUS_CONFIRMED)
        except Upload.DoesNotExist:
            raise serializers.ValidationError('El archivo no existe o todavía no está confirmado.')

        if course_slug:
            try:
                attrs['course'] = Course.objects.get(slug=course_slug, deleted_at__isnull=True)
            except Course.DoesNotExist:
                raise serializers.ValidationError('No existe un curso con ese slug.')
            attrs['lesson'] = None
        else:
            try:
                attrs['lesson'] = Lesson.objects.get(pk=lesson_id)
            except Lesson.DoesNotExist:
                raise serializers.ValidationError('No existe esa lección.')
            attrs['course'] = None

        return attrs

    def save(self, **kwargs):
        return Material.objects.create(
            course=self.validated_data['course'],
            lesson=self.validated_data['lesson'],
            title=self.validated_data['title'],
            file=self.validated_data['upload'],
            order=self.validated_data['order'],
        )
