from django.conf import settings
from django.db import models


class Upload(models.Model):
    """Rastrea el ciclo de vida de un archivo subido directo a R2 (el
    backend nunca recibe los bytes): desde que se genera la URL firmada
    hasta que Celery valida el archivo ya subido y lo confirma o lo rechaza
    (borrándolo de R2)."""

    KIND_IMAGE = 'image'
    KIND_VIDEO = 'video'
    KIND_DOCUMENT = 'document'
    KIND_CHOICES = (
        (KIND_IMAGE, 'Imagen'),
        (KIND_VIDEO, 'Video'),
        (KIND_DOCUMENT, 'Documento'),
    )

    VISIBILITY_PUBLIC = 'public'
    VISIBILITY_PRIVATE = 'private'
    VISIBILITY_CHOICES = (
        (VISIBILITY_PUBLIC, 'Público'),
        (VISIBILITY_PRIVATE, 'Privado'),
    )

    STATUS_PENDING = 'pending'        # presign generado, esperando que el archivo llegue a R2
    STATUS_UPLOADING = 'uploading'    # multipart iniciado (video)
    STATUS_VALIDATING = 'validating'  # archivo en R2, validación corriendo en Celery
    STATUS_CONFIRMED = 'confirmed'    # validado y aceptado
    STATUS_REJECTED = 'rejected'      # no pasó la validación; objeto borrado de R2
    STATUS_ABORTED = 'aborted'        # cancelado por el cliente
    STATUS_CHOICES = (
        (STATUS_PENDING, 'Pendiente'),
        (STATUS_UPLOADING, 'Subiendo'),
        (STATUS_VALIDATING, 'Validando'),
        (STATUS_CONFIRMED, 'Confirmado'),
        (STATUS_REJECTED, 'Rechazado'),
        (STATUS_ABORTED, 'Cancelado'),
    )

    # Ciclo de vida del transcode a HLS adaptativo (solo aplica a
    # kind=video) — ver uploads.hls.transcode_to_hls, disparado por
    # uploads.tasks.transcode_video_task justo después de STATUS_CONFIRMED.
    # Los archivos generados (manifest + segmentos) viven en el mismo
    # bucket que el original, bajo el prefijo `hls/<upload.id>/`.
    HLS_STATUS_NOT_APPLICABLE = 'not_applicable'
    HLS_STATUS_PENDING = 'pending'
    HLS_STATUS_PROCESSING = 'processing'
    HLS_STATUS_READY = 'ready'
    HLS_STATUS_FAILED = 'failed'
    HLS_STATUS_CHOICES = (
        (HLS_STATUS_NOT_APPLICABLE, 'No aplica'),
        (HLS_STATUS_PENDING, 'Pendiente'),
        (HLS_STATUS_PROCESSING, 'Procesando'),
        (HLS_STATUS_READY, 'Listo'),
        (HLS_STATUS_FAILED, 'Falló'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='uploads')
    key = models.CharField(max_length=500, unique=True)
    folder = models.CharField(max_length=20)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES, default=VISIBILITY_PUBLIC)
    bucket = models.CharField(max_length=100, default='')
    content_type = models.CharField(max_length=100)
    declared_size = models.BigIntegerField()
    multipart_upload_id = models.CharField(max_length=1024, blank=True, default='')
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_PENDING)
    rejection_reason = models.CharField(max_length=255, blank=True, default='')
    hls_status = models.CharField(max_length=20, choices=HLS_STATUS_CHOICES, default=HLS_STATUS_NOT_APPLICABLE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.key} ({self.status})'
