import logging

from django.conf import settings
from django.db.models import Prefetch
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from uploads import r2_client
from uploads.models import Upload

from . import hls_tokens
from .emails import send_access_granted_notification
from .models import Category, Course, Lesson, LessonProgress, Material, Module
from .permissions import IsEnrolledInCourse, user_is_enrolled
from .serializers import (
    AdminEnrollSerializer,
    CategorySerializer,
    CourseDetailSerializer,
    CourseFilterSerializer,
    CourseListSerializer,
    MaterialCreateSerializer,
    MaterialSerializer,
)

logger = logging.getLogger(__name__)


class CourseListView(generics.ListAPIView):
    """GET /api/courses/ — catálogo público. Staff ve también los borradores.
    Filtros opcionales por query params: `?category=<slug>` y `?level=<beginner|advanced|expert>`."""

    serializer_class = CourseListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        filters = CourseFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)

        qs = Course.objects.select_related('thumbnail').prefetch_related('categories').filter(
            deleted_at__isnull=True,
        )
        if not (self.request.user.is_authenticated and self.request.user.is_staff):
            qs = qs.filter(status=Course.STATUS_PUBLISHED)

        category_slug = filters.validated_data.get('category')
        if category_slug:
            qs = qs.filter(categories__slug=category_slug)

        level = filters.validated_data.get('level')
        if level:
            qs = qs.filter(level=level)

        return qs.distinct()


class CourseDetailView(generics.RetrieveAPIView):
    """GET /api/courses/<slug>/ — página de presentación con temario completo.
    DELETE /api/courses/<slug>/ — borrado suave, solo staff (ver
    `Course.soft_delete`): nunca borra la fila ni las inscripciones/órdenes
    que la referencian, solo la oculta del catálogo/detalle y evita nuevas
    compras/inscripciones. El borrado real y permanente sigue siendo
    exclusivo de `/admin/` (bloqueado ahí si hay inscripciones activas)."""

    serializer_class = CourseDetailSerializer
    lookup_field = 'slug'

    def get_permissions(self):
        if self.request.method == 'DELETE':
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        user = self.request.user

        lesson_qs = Lesson.objects.select_related('video').prefetch_related('materials')
        if user.is_authenticated:
            # Prefetch filtrado al usuario actual, en vez de que
            # LessonSerializer.get_completed consulte una lección a la vez
            # (N+1 sobre el temario completo).
            lesson_qs = lesson_qs.prefetch_related(
                Prefetch(
                    'progress_entries',
                    queryset=LessonProgress.objects.filter(user=user),
                    to_attr='user_progress',
                ),
            )

        qs = Course.objects.select_related('thumbnail').prefetch_related(
            'categories',
            'materials',
            Prefetch('modules', queryset=Module.objects.prefetch_related(
                Prefetch('lessons', queryset=lesson_qs),
            )),
        ).filter(deleted_at__isnull=True)
        if not (user.is_authenticated and user.is_staff):
            qs = qs.filter(status=Course.STATUS_PUBLISHED)
        return qs

    def delete(self, request, *args, **kwargs):
        course = self.get_object()
        course.soft_delete()

        # Import diferido: payments importa de courses.models a nivel de
        # módulo, así que un import arriba de este archivo crearía un ciclo.
        from payments.stripe_client import archive_course_in_stripe
        try:
            archive_course_in_stripe(course)
        except Exception:
            logger.exception('No se pudo archivar el curso %s en Stripe tras el borrado suave', course.pk)

        return Response(status=204)


class CategoryListView(generics.ListAPIView):
    """GET /api/courses/categories/ — todas las categorías, para armar los
    filtros del catálogo en el frontend."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None


class LessonVideoView(APIView):
    """Genera la URL de reproducción firmada para el video de una lección,
    igual que uploads.PlaybackUrlView pero el permiso es 'estar inscrito en
    el curso' en vez de 'ser staff'."""

    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]

    def get(self, request, slug, lesson_id):
        lesson = get_object_or_404(Lesson, pk=lesson_id, module__course__slug=slug)
        self.check_object_permissions(request, lesson)

        if lesson.video_id is None or lesson.video.status != Upload.STATUS_CONFIRMED:
            return Response({'detail': 'Esta lección todavía no tiene video disponible.'}, status=404)

        url = r2_client.generate_presigned_get(
            lesson.video.bucket, lesson.video.key, expires_in=settings.UPLOADS_PLAYBACK_URL_EXPIRES_IN,
        )
        response_data = {'playback_url': url, 'expires_in': settings.UPLOADS_PLAYBACK_URL_EXPIRES_IN}
        if lesson.video.hls_status == Upload.HLS_STATUS_READY:
            # El player puede preferir esto sobre `playback_url` (calidad
            # adaptativa 360p/480p/720p en vez de un solo archivo fijo) —
            # ver LessonHLSView.
            response_data['hls_master_url'] = request.build_absolute_uri(
                reverse('lesson-hls', args=[slug, lesson_id, 'master.m3u8']),
            )
        return Response(response_data)


def _rewrite_hls_playlist(content, token):
    """Reescribe cada línea que no sea comentario del manifest (sub-playlist
    o segmento) para que lleve el token de reproducción en la query string
    — un reproductor HLS resuelve esas líneas como URLs relativas y nunca
    reenvía el Authorization ni el query string original de la petición
    que trajo este manifest."""
    lines = content.decode('utf-8').splitlines()
    rewritten = []
    for line in lines:
        if line and not line.startswith('#'):
            separator = '&' if '?' in line else '?'
            line = f'{line}{separator}token={token}'
        rewritten.append(line)
    return ('\n'.join(rewritten) + '\n').encode('utf-8')


class LessonHLSView(APIView):
    """GET /.../lessons/<id>/hls/<subpath> — sirve el manifest y los
    segmentos HLS adaptativos de una lección (360p/480p/720p, ver
    `uploads.hls.transcode_to_hls`).

    La primera petición (`master.m3u8`, sin `?token=`) exige JWT + estar
    inscrito, igual que el resto de la API, y devuelve el manifest
    reescrito con un token de reproducción de corta duración anexado a
    cada línea (ver `courses.hls_tokens`). Las peticiones siguientes
    (sub-playlists y segmentos, que el propio navegador dispara al
    resolver URLs relativas del manifest) llegan sin el header
    Authorization — ni hls.js lo reenvía por default en cada request, y
    Safari (HLS nativo) no soporta headers custom en absoluto — así que se
    autentican con ese token en la query string en su lugar."""

    def get_permissions(self):
        if self.request.query_params.get('token'):
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEnrolledInCourse()]

    def get(self, request, slug, lesson_id, subpath):
        lesson = get_object_or_404(Lesson, pk=lesson_id, module__course__slug=slug)

        token = request.query_params.get('token', '')
        if token:
            if not hls_tokens.verify_token(token, lesson.id):
                return Response(status=403)
        else:
            self.check_object_permissions(request, lesson)
            token = hls_tokens.generate_token(lesson.id)

        if lesson.video_id is None or lesson.video.hls_status != Upload.HLS_STATUS_READY:
            return Response({'detail': 'Este video todavía no tiene calidad adaptativa disponible.'}, status=404)

        if '..' in subpath or subpath.startswith('/'):
            return Response(status=400)

        key = f'hls/{lesson.video_id}/{subpath}'
        body = r2_client.get_object_body(lesson.video.bucket, key)

        if subpath.endswith('.m3u8'):
            return HttpResponse(_rewrite_hls_playlist(body, token), content_type='application/vnd.apple.mpegurl')
        return HttpResponse(body, content_type='video/mp2t')


class LessonCompleteView(APIView):
    """POST /.../complete/ — marca la lección como vista para el usuario actual."""

    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]

    def post(self, request, slug, lesson_id):
        lesson = get_object_or_404(Lesson, pk=lesson_id, module__course__slug=slug)
        self.check_object_permissions(request, lesson)

        LessonProgress.objects.update_or_create(
            user=request.user, lesson=lesson, defaults={'completed_at': timezone.now()},
        )
        return Response({'detail': 'Lección marcada como completada.'})


class CourseProgressView(APIView):
    """GET /.../progress/ — total de lecciones vs. completadas, en % para el usuario actual."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, slug):
        course = get_object_or_404(Course, slug=slug)
        if not user_is_enrolled(request.user, course):
            return Response({'detail': 'No estás inscrito en este curso.'}, status=403)

        lessons = Lesson.objects.filter(module__course=course)
        total = lessons.count()
        completed = LessonProgress.objects.filter(
            user=request.user, lesson__in=lessons, completed_at__isnull=False,
        ).count()
        percent = round((completed / total) * 100, 1) if total else 0.0

        return Response({'total_lessons': total, 'completed_lessons': completed, 'percent': percent})


class AdminEnrollView(APIView):
    """Inscribe manualmente a un usuario en un curso — cubre el caso de
    'transferencia bancaria: el administrador activa el acceso manualmente'."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = AdminEnrollSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save()
        send_access_granted_notification(enrollment)
        return Response({'id': enrollment.id, 'status': enrollment.status, 'modality': enrollment.modality})


class MaterialCreateView(APIView):
    """Anexa un archivo ya subido y confirmado en `uploads` (PDF, imagen, lo
    que sea) como material de apoyo de un curso o de una lección puntual.
    Cualquier usuario `is_staff` puede usarlo, no solo superusuarios."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = MaterialCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        material = serializer.save()
        return Response(MaterialSerializer(material).data, status=201)


class MaterialDownloadView(APIView):
    """URL de descarga del material: fija si es público, firmada de corta
    duración si es privado. Requiere estar inscrito en el curso del material
    (directo o a través de la lección) — o ser staff."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, material_id):
        material = get_object_or_404(
            Material.objects.select_related('course', 'lesson__module__course', 'file'), pk=material_id,
        )

        if not user_is_enrolled(request.user, material.related_course):
            return Response({'detail': 'No estás inscrito en este curso.'}, status=403)

        upload = material.file
        if upload.status != Upload.STATUS_CONFIRMED:
            return Response({'detail': 'Este material todavía no está disponible.'}, status=404)

        if upload.visibility == Upload.VISIBILITY_PUBLIC:
            url = r2_client.public_url_for(upload.key)
        else:
            url = r2_client.generate_presigned_get(
                upload.bucket, upload.key, expires_in=settings.UPLOADS_PLAYBACK_URL_EXPIRES_IN,
            )

        return Response({'download_url': url})
