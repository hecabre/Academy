import math
import uuid

import boto3
from botocore.client import Config
from django.conf import settings


def _client():
    """Cliente S3 (boto3) configurado para hablar con R2 (path-style, SigV4)."""
    return boto3.client(
        's3',
        endpoint_url=settings.R2_ENDPOINT,
        aws_access_key_id=settings.R2_ACCESS_KEY,
        aws_secret_access_key=settings.R2_SECRET_KEY,
        region_name='auto',
        config=Config(signature_version='s3v4', s3={'addressing_style': 'path'}),
    )


def build_object_key(filename, folder):
    """Genera una key única (uuid + nombre saneado) dentro de la carpeta dada."""
    safe_name = filename.replace('/', '_').replace('\\', '_')
    return f'{folder}/{uuid.uuid4()}-{safe_name}'


def public_url_for(key):
    """Solo válido para objetos del bucket público (R2_BUCKET_NAME)."""
    return f'{settings.R2_PUBLIC_URL.rstrip("/")}/{key}'


def generate_presigned_put(bucket, key, content_type, expires_in=300):
    """URL firmada para subir un archivo pequeño en un solo PUT (5 min por defecto)."""
    return _client().generate_presigned_url(
        'put_object',
        Params={'Bucket': bucket, 'Key': key, 'ContentType': content_type},
        ExpiresIn=expires_in,
    )


def generate_presigned_get(bucket, key, expires_in=600):
    """URL de lectura temporal — para servir contenido del bucket privado."""
    return _client().generate_presigned_url(
        'get_object',
        Params={'Bucket': bucket, 'Key': key},
        ExpiresIn=expires_in,
    )


def create_multipart_upload(bucket, key, content_type):
    """Inicia un multipart upload (archivos grandes) y devuelve su UploadId."""
    response = _client().create_multipart_upload(Bucket=bucket, Key=key, ContentType=content_type)
    return response['UploadId']


def plan_multipart_parts(size, part_size=None):
    """Cuántas partes de `part_size` bytes hacen falta para subir `size` bytes."""
    part_size = part_size or settings.UPLOADS_MULTIPART_PART_SIZE
    return max(1, math.ceil(size / part_size))


def generate_presigned_upload_part(bucket, key, upload_id, part_number, expires_in=43200):
    """URL firmada para subir una parte del multipart (12h por defecto, para
    dar tiempo a subidas largas en conexiones lentas)."""
    return _client().generate_presigned_url(
        'upload_part',
        Params={'Bucket': bucket, 'Key': key, 'UploadId': upload_id, 'PartNumber': part_number},
        ExpiresIn=expires_in,
    )


def complete_multipart_upload(bucket, key, upload_id, parts):
    """Cierra el multipart upload uniendo las partes (cada una con su ETag)."""
    _client().complete_multipart_upload(
        Bucket=bucket,
        Key=key,
        UploadId=upload_id,
        MultipartUpload={
            'Parts': [{'PartNumber': p['part_number'], 'ETag': p['etag']} for p in parts],
        },
    )


def abort_multipart_upload(bucket, key, upload_id):
    """Cancela un multipart upload en curso (limpia las partes ya subidas en R2)."""
    _client().abort_multipart_upload(Bucket=bucket, Key=key, UploadId=upload_id)


def head_object(bucket, key):
    """Metadata del objeto (tamaño, content-type) sin descargar el contenido."""
    return _client().head_object(Bucket=bucket, Key=key)


def get_object_range(bucket, key, start, end):
    """Descarga solo el rango de bytes [start, end] — usado para leer la
    firma binaria del archivo sin bajarlo completo."""
    response = _client().get_object(Bucket=bucket, Key=key, Range=f'bytes={start}-{end}')
    return response['Body'].read()


def delete_object(bucket, key):
    _client().delete_object(Bucket=bucket, Key=key)


def put_object(bucket, key, body, content_type):
    """Sube un objeto directo desde el servidor (a diferencia de
    `generate_presigned_put`, que es para que el cliente suba él mismo) —
    usado por `uploads.hls.transcode_to_hls` para subir el manifest y los
    segmentos generados por ffmpeg."""
    _client().put_object(Bucket=bucket, Key=key, Body=body, ContentType=content_type)


def get_object_body(bucket, key):
    """Descarga el objeto completo — usado para servir manifest/segmentos
    HLS a través del proxy de Django (ver `courses.views.LessonHLSView`),
    ya que un video privado no se puede repartir con una sola URL firmada
    por objeto cuando son decenas de archivos (manifest + variantes +
    segmentos)."""
    response = _client().get_object(Bucket=bucket, Key=key)
    return response['Body'].read()
