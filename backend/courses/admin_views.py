import logging

from rest_framework import generics, permissions

from .admin_serializers import (
    CategoryAdminSerializer,
    CourseAdminSerializer,
    EnrollmentAdminSerializer,
    LessonAdminSerializer,
    MaterialAdminSerializer,
    ModuleAdminSerializer,
)
from .models import Category, Course, Enrollment, Lesson, Material, Module

logger = logging.getLogger(__name__)


def _sync_course_stripe(course):
    """Misma lógica que `CourseAdmin.save_model` (Django admin): sincroniza
    Product/Price en Stripe si el curso tiene algún precio activo. Si Stripe
    falla, el curso queda guardado igual — el checkout reintenta la
    sincronización justo antes de cobrar."""
    needs_sync = (course.price and course.price > 0) or course.is_presential or course.is_live
    if not needs_sync:
        return
    from payments.stripe_client import sync_course_to_stripe
    try:
        sync_course_to_stripe(course)
    except Exception:
        logger.exception('Error sincronizando curso %s con Stripe', course.pk)


class CategoryAdminListCreateView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategoryAdminSerializer
    permission_classes = [permissions.IsAdminUser]


class CategoryAdminDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Category.objects.all()
    serializer_class = CategoryAdminSerializer
    permission_classes = [permissions.IsAdminUser]


class CourseAdminListCreateView(generics.ListCreateAPIView):
    """Igual que /api/courses/ pero para el panel de administración propio:
    incluye borradores y cursos borrados suavemente (para poder
    restaurarlos), y permite crear cursos — el catálogo público no expone
    creación."""

    serializer_class = CourseAdminSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        return Course.objects.select_related('thumbnail').prefetch_related('categories').all()

    def perform_create(self, serializer):
        course = serializer.save()
        _sync_course_stripe(course)


class CourseAdminDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Edición completa de un curso desde el panel propio. El DELETE aquí es
    el mismo borrado suave que ya usa `CourseDetailView.delete` (nunca
    destruye la fila ni las inscripciones/órdenes que la referencian)."""

    queryset = Course.objects.all()
    serializer_class = CourseAdminSerializer
    permission_classes = [permissions.IsAdminUser]

    def perform_update(self, serializer):
        course = serializer.save()
        _sync_course_stripe(course)

    def perform_destroy(self, instance):
        instance.soft_delete()
        from payments.stripe_client import archive_course_in_stripe
        try:
            archive_course_in_stripe(instance)
        except Exception:
            logger.exception('No se pudo archivar el curso %s en Stripe tras el borrado suave', instance.pk)


class ModuleAdminListCreateView(generics.ListCreateAPIView):
    serializer_class = ModuleAdminSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        qs = Module.objects.select_related('course').all()
        course_id = self.request.query_params.get('course')
        if course_id:
            qs = qs.filter(course_id=course_id)
        return qs


class ModuleAdminDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Module.objects.all()
    serializer_class = ModuleAdminSerializer
    permission_classes = [permissions.IsAdminUser]


class LessonAdminListCreateView(generics.ListCreateAPIView):
    serializer_class = LessonAdminSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        qs = Lesson.objects.select_related('module', 'video').all()
        module_id = self.request.query_params.get('module')
        if module_id:
            qs = qs.filter(module_id=module_id)
        return qs


class LessonAdminDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Lesson.objects.all()
    serializer_class = LessonAdminSerializer
    permission_classes = [permissions.IsAdminUser]


class MaterialAdminListCreateView(generics.ListCreateAPIView):
    serializer_class = MaterialAdminSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        qs = Material.objects.select_related('course', 'lesson', 'file').all()
        course_id = self.request.query_params.get('course')
        if course_id:
            qs = qs.filter(course_id=course_id)
        lesson_id = self.request.query_params.get('lesson')
        if lesson_id:
            qs = qs.filter(lesson_id=lesson_id)
        return qs


class MaterialAdminDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Material.objects.all()
    serializer_class = MaterialAdminSerializer
    permission_classes = [permissions.IsAdminUser]


class EnrollmentAdminListView(generics.ListAPIView):
    serializer_class = EnrollmentAdminSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        qs = Enrollment.objects.select_related('user', 'course').all()
        course_id = self.request.query_params.get('course')
        if course_id:
            qs = qs.filter(course_id=course_id)
        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        return qs


class EnrollmentAdminDetailView(generics.RetrieveUpdateAPIView):
    """Solo lectura + edición de `status`/`expires_at` (p.ej. revocar
    acceso). Crear una inscripción sigue siendo trabajo de `AdminEnrollView`."""

    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentAdminSerializer
    permission_classes = [permissions.IsAdminUser]
