from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from . import r2_client
from .models import Upload
from .serializers import (
    AbortUploadSerializer,
    CompleteMultipartUploadSerializer,
    ConfirmUploadSerializer,
    PresignedUploadRequestSerializer,
)
from .tasks import validate_upload_task


class PresignedUploadView(APIView):
    """Genera lo necesario para que el panel de administración suba un
    archivo directo a R2. Imágenes y documentos (PDF): una URL PUT simple.
    Videos: un multipart upload (varias URLs, una por parte) para poder subir
    archivos grandes de forma confiable. `visibility` decide el bucket:
    'public' (contenido de marketing, servido por dominio propio) o 'private'
    (video/material de curso, solo accesible con URLs firmadas)."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = PresignedUploadRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        key = r2_client.build_object_key(data['filename'], data['folder'])
        bucket = data['bucket']

        if data['kind'] in (Upload.KIND_IMAGE, Upload.KIND_DOCUMENT):
            upload = Upload.objects.create(
                user=request.user, key=key, folder=data['folder'], kind=data['kind'],
                content_type=data['content_type'], declared_size=data['size'],
                visibility=data['visibility'], bucket=bucket, status=Upload.STATUS_PENDING,
            )
            upload_url = r2_client.generate_presigned_put(bucket, key, data['content_type'])
            return Response({
                'id': upload.id,
                'key': key,
                'upload_url': upload_url,
            })

        multipart_upload_id = r2_client.create_multipart_upload(bucket, key, data['content_type'])
        upload = Upload.objects.create(
            user=request.user, key=key, folder=data['folder'], kind=Upload.KIND_VIDEO,
            content_type=data['content_type'], declared_size=data['size'],
            visibility=data['visibility'], bucket=bucket,
            multipart_upload_id=multipart_upload_id, status=Upload.STATUS_UPLOADING,
        )

        part_count = r2_client.plan_multipart_parts(data['size'])
        parts = [
            {
                'part_number': part_number,
                'url': r2_client.generate_presigned_upload_part(bucket, key, multipart_upload_id, part_number),
            }
            for part_number in range(1, part_count + 1)
        ]

        return Response({
            'id': upload.id,
            'key': key,
            'multipart_upload_id': multipart_upload_id,
            'parts': parts,
        })


class CompleteMultipartUploadView(APIView):
    """Cierra un multipart upload de video y encola la validación en Celery
    (ffprobe/descargas pueden tardar; no deben bloquear el request)."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = CompleteMultipartUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        upload = get_object_or_404(
            Upload, id=data['id'], user=request.user, kind=Upload.KIND_VIDEO, status=Upload.STATUS_UPLOADING,
        )

        r2_client.complete_multipart_upload(upload.bucket, upload.key, upload.multipart_upload_id, data['parts'])

        upload.status = Upload.STATUS_VALIDATING
        upload.save(update_fields=['status', 'updated_at'])
        validate_upload_task.delay(upload.id)

        return Response({'id': upload.id, 'status': upload.status})


class ConfirmUploadView(APIView):
    """Marca una imagen o documento ya subido con PUT simple como listo para
    validar, y encola la validación en Celery."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = ConfirmUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        upload = get_object_or_404(
            Upload, id=serializer.validated_data['id'], user=request.user,
            kind__in=(Upload.KIND_IMAGE, Upload.KIND_DOCUMENT), status=Upload.STATUS_PENDING,
        )

        upload.status = Upload.STATUS_VALIDATING
        upload.save(update_fields=['status', 'updated_at'])
        validate_upload_task.delay(upload.id)

        return Response({'id': upload.id, 'status': upload.status})


class UploadStatusView(APIView):
    """El panel hace polling aquí hasta que status sea 'confirmed' o 'rejected'.
    Para contenido privado no se incluye ninguna URL: hay que pedirla aparte
    en /playback-url/ (se genera al vuelo, con expiración corta)."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request, pk):
        upload = get_object_or_404(Upload, pk=pk, user=request.user)

        data = {'id': upload.id, 'status': upload.status, 'visibility': upload.visibility}
        if upload.status == Upload.STATUS_CONFIRMED and upload.visibility == Upload.VISIBILITY_PUBLIC:
            data['public_url'] = r2_client.public_url_for(upload.key)
        elif upload.status == Upload.STATUS_REJECTED:
            data['detail'] = upload.rejection_reason

        return Response(data)


class PlaybackUrlView(APIView):
    """Genera una URL de lectura firmada y de expiración corta para contenido
    del bucket privado. Restringido a admin (uso desde el panel); el mismo
    patrón (r2_client.generate_presigned_get + expiración corta) lo reutiliza
    `courses.views.LessonVideoView` pero exigiendo estar inscrito en el curso
    en vez de ser staff."""

    permission_classes = [permissions.IsAdminUser]

    def get(self, request, pk):
        upload = get_object_or_404(
            Upload, pk=pk, user=request.user,
            visibility=Upload.VISIBILITY_PRIVATE, status=Upload.STATUS_CONFIRMED,
        )

        url = r2_client.generate_presigned_get(
            upload.bucket, upload.key, expires_in=settings.UPLOADS_PLAYBACK_URL_EXPIRES_IN,
        )

        return Response({'playback_url': url, 'expires_in': settings.UPLOADS_PLAYBACK_URL_EXPIRES_IN})


class AbortUploadView(APIView):
    """Cancela una subida en curso: aborta el multipart (video) o borra el
    objeto ya subido (imagen)."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = AbortUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        upload = get_object_or_404(Upload, id=serializer.validated_data['id'], user=request.user)

        if upload.kind == Upload.KIND_VIDEO and upload.multipart_upload_id:
            r2_client.abort_multipart_upload(upload.bucket, upload.key, upload.multipart_upload_id)
        else:
            r2_client.delete_object(upload.bucket, upload.key)

        upload.status = Upload.STATUS_ABORTED
        upload.save(update_fields=['status', 'updated_at'])

        return Response({'detail': 'Subida cancelada.'})
