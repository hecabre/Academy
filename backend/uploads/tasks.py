import logging

from celery import shared_task

from . import r2_client
from .hls import transcode_to_hls
from .models import Upload
from .validation import ValidationError, validate_upload

logger = logging.getLogger(__name__)

# Reintentos ante fallas transitorias (red, R2 caído, etc) — sin esto el
# Upload se queda atascado en STATUS_VALIDATING para siempre, ya que no hay
# ningún job que barra tareas fallidas.
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 30

# El transcode a HLS es mucho más caro (minutos, no segundos) que la
# validación — menos reintentos, con más espera entre cada uno.
HLS_MAX_RETRIES = 2
HLS_RETRY_BACKOFF_SECONDS = 60


@shared_task(bind=True, max_retries=MAX_RETRIES)
def validate_upload_task(self, upload_id):
    """Corre `validate_upload` fuera del request/response (ffprobe y
    descargas de validación pueden tardar varios segundos). Si falla, borra
    el objeto de R2 y marca el Upload como rechazado; si pasa, lo confirma."""
    try:
        upload = Upload.objects.get(pk=upload_id)
    except Upload.DoesNotExist:
        return

    try:
        validate_upload(upload)
    except ValidationError as exc:
        r2_client.delete_object(upload.bucket, upload.key)
        upload.status = Upload.STATUS_REJECTED
        upload.rejection_reason = str(exc)
        upload.save(update_fields=['status', 'rejection_reason', 'updated_at'])
        return
    except Exception as exc:
        logger.exception('Error transitorio validando upload %s', upload_id)
        try:
            raise self.retry(exc=exc, countdown=RETRY_BACKOFF_SECONDS)
        except self.MaxRetriesExceededError:
            upload.status = Upload.STATUS_REJECTED
            upload.rejection_reason = 'No se pudo validar el archivo tras varios intentos.'
            upload.save(update_fields=['status', 'rejection_reason', 'updated_at'])
        return

    upload.status = Upload.STATUS_CONFIRMED
    upload.save(update_fields=['status', 'updated_at'])

    if upload.kind == Upload.KIND_VIDEO:
        upload.hls_status = Upload.HLS_STATUS_PENDING
        upload.save(update_fields=['hls_status'])
        transcode_video_task.delay(upload.id)


@shared_task(bind=True, max_retries=HLS_MAX_RETRIES)
def transcode_video_task(self, upload_id):
    """Genera las variantes HLS (360p/480p/720p) de un video ya confirmado
    — ver `uploads.hls.transcode_to_hls`. Corre después de
    `validate_upload_task`, nunca antes: no tiene sentido transcodificar
    algo que todavía podría rechazarse."""
    try:
        upload = Upload.objects.get(pk=upload_id)
    except Upload.DoesNotExist:
        return

    upload.hls_status = Upload.HLS_STATUS_PROCESSING
    upload.save(update_fields=['hls_status'])

    try:
        transcode_to_hls(upload)
    except Exception as exc:
        logger.exception('Error transcodificando a HLS el upload %s', upload_id)
        try:
            raise self.retry(exc=exc, countdown=HLS_RETRY_BACKOFF_SECONDS)
        except self.MaxRetriesExceededError:
            upload.hls_status = Upload.HLS_STATUS_FAILED
            upload.save(update_fields=['hls_status'])
        return

    upload.hls_status = Upload.HLS_STATUS_READY
    upload.save(update_fields=['hls_status'])
