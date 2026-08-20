import io
import json
import subprocess

import requests
from django.conf import settings
from PIL import Image

from . import r2_client

ALLOWED_IMAGE_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
ALLOWED_VIDEO_CONTENT_TYPES = {'video/mp4'}
ALLOWED_DOCUMENT_CONTENT_TYPES = {'application/pdf'}


class ValidationError(Exception):
    """Archivo rechazado: tamaño, firma o dimensiones fuera de lo permitido."""


def _check_image_signature(head):
    """Identifica el formato real por los primeros bytes (magic numbers),
    no por la extensión/Content-Type que mandó el cliente. None si no
    coincide con ningún formato soportado."""
    if head.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if head.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if head[0:4] == b'RIFF' and head[8:12] == b'WEBP':
        return 'image/webp'
    return None


def _check_mp4_signature(head):
    # Caja "ftyp" del contenedor ISO BMFF (MP4/MOV): bytes 4-8.
    return head[4:8] == b'ftyp'


def _check_pdf_signature(head):
    return head.startswith(b'%PDF-')


def _readable_url(upload):
    """URL desde la que se puede leer el archivo por HTTP para validarlo:
    la pública si el bucket es público, o una firmada temporal si es privado
    (el bucket privado no tiene dominio público, por diseño)."""
    if upload.visibility == upload.VISIBILITY_PRIVATE:
        return r2_client.generate_presigned_get(
            upload.bucket, upload.key, expires_in=settings.UPLOADS_VALIDATION_URL_EXPIRES_IN,
        )
    return r2_client.public_url_for(upload.key)


def validate_image(upload):
    """Descarga la imagen completa (ya está acotada a UPLOADS_MAX_IMAGE_SIZE_BYTES)
    y valida tamaño, firma binaria real y dimensiones."""
    head_meta = r2_client.head_object(upload.bucket, upload.key)
    size = head_meta['ContentLength']

    if size > settings.UPLOADS_MAX_IMAGE_SIZE_BYTES:
        raise ValidationError(f'La imagen pesa {size} bytes, el máximo es {settings.UPLOADS_MAX_IMAGE_SIZE_BYTES}.')

    response = requests.get(_readable_url(upload), timeout=30)
    response.raise_for_status()
    content = response.content

    detected_type = _check_image_signature(content[:16])
    if detected_type is None or detected_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise ValidationError('El archivo no es una imagen JPEG, PNG o WEBP válida.')

    try:
        with Image.open(io.BytesIO(content)) as image:
            width, height = image.size
    except Exception as exc:
        raise ValidationError('No se pudo leer la imagen.') from exc

    if width > settings.UPLOADS_MAX_IMAGE_WIDTH or height > settings.UPLOADS_MAX_IMAGE_HEIGHT:
        raise ValidationError(
            f'La imagen mide {width}x{height}px; el máximo permitido es '
            f'{settings.UPLOADS_MAX_IMAGE_WIDTH}x{settings.UPLOADS_MAX_IMAGE_HEIGHT}px.',
        )


def validate_video(upload):
    """No descarga el archivo completo (puede pesar decenas de GB): valida el
    tamaño con un HEAD, la firma con un GET por rango, y la resolución con
    ffprobe apuntando a una URL legible (pública o firmada temporal si el
    bucket es privado) que solo lee los metadatos necesarios."""
    head_meta = r2_client.head_object(upload.bucket, upload.key)
    size = head_meta['ContentLength']

    if size > settings.UPLOADS_MAX_VIDEO_SIZE_BYTES:
        raise ValidationError(f'El video pesa {size} bytes, el máximo es {settings.UPLOADS_MAX_VIDEO_SIZE_BYTES}.')

    head_bytes = r2_client.get_object_range(upload.bucket, upload.key, 0, 15)
    if not _check_mp4_signature(head_bytes):
        raise ValidationError('El archivo no es un MP4 válido.')

    readable_url = _readable_url(upload)
    try:
        result = subprocess.run(
            [
                'ffprobe', '-v', 'error',
                '-select_streams', 'v:0',
                '-show_entries', 'stream=width,height',
                '-show_entries', 'format=duration',
                '-of', 'json',
                readable_url,
            ],
            capture_output=True, text=True, timeout=60, check=True,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValidationError('No se pudo leer la metadata del video.') from exc

    try:
        probe = json.loads(result.stdout)
        stream = probe['streams'][0]
        width, height = int(stream['width']), int(stream['height'])
        duration = float(probe['format']['duration'])
    except (KeyError, IndexError, ValueError, json.JSONDecodeError) as exc:
        raise ValidationError('No se pudo interpretar la metadata del video.') from exc

    if duration <= 0:
        raise ValidationError('El video no tiene una duración válida.')

    if width > settings.UPLOADS_MAX_VIDEO_WIDTH or height > settings.UPLOADS_MAX_VIDEO_HEIGHT:
        raise ValidationError(
            f'El video mide {width}x{height}px; el máximo permitido es '
            f'{settings.UPLOADS_MAX_VIDEO_WIDTH}x{settings.UPLOADS_MAX_VIDEO_HEIGHT}px (4K).',
        )


def validate_document(upload):
    """PDFs (material de apoyo descargable): tamaño real vía HEAD y firma
    binaria (%PDF-) por rango, sin descargar el archivo completo."""
    head_meta = r2_client.head_object(upload.bucket, upload.key)
    size = head_meta['ContentLength']

    if size > settings.UPLOADS_MAX_DOCUMENT_SIZE_BYTES:
        raise ValidationError(
            f'El documento pesa {size} bytes, el máximo es {settings.UPLOADS_MAX_DOCUMENT_SIZE_BYTES}.',
        )

    head_bytes = r2_client.get_object_range(upload.bucket, upload.key, 0, 4)
    if not _check_pdf_signature(head_bytes):
        raise ValidationError('El archivo no es un PDF válido.')


def validate_upload(upload):
    """Punto de entrada usado por la tarea de Celery: despacha según el tipo
    de archivo. Lanza `ValidationError` si el archivo no pasa la validación."""
    if upload.kind == upload.KIND_IMAGE:
        validate_image(upload)
    elif upload.kind == upload.KIND_VIDEO:
        validate_video(upload)
    else:
        validate_document(upload)
