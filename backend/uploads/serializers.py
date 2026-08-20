from django.conf import settings
from rest_framework import serializers

from .models import Upload
from .validation import ALLOWED_DOCUMENT_CONTENT_TYPES, ALLOWED_IMAGE_CONTENT_TYPES, ALLOWED_VIDEO_CONTENT_TYPES


def _bucket_for_visibility(visibility):
    """Bucket físico de R2 al que va el archivo según `visibility`."""
    if visibility == Upload.VISIBILITY_PRIVATE:
        return settings.R2_PRIVATE_BUCKET_NAME
    return settings.R2_BUCKET_NAME


class PresignedUploadRequestSerializer(serializers.Serializer):
    """Valida la solicitud de subida: tipo de archivo permitido, tamaño
    declarado dentro del límite, y resuelve a qué bucket va (`kind`/`bucket`
    quedan en `validated_data` para que la vista no repita la lógica)."""

    filename = serializers.CharField(max_length=255)
    content_type = serializers.CharField(max_length=100)
    size = serializers.IntegerField(min_value=1)
    folder = serializers.ChoiceField(choices=['courses', 'avatars', 'materials'], default='courses')
    visibility = serializers.ChoiceField(choices=Upload.VISIBILITY_CHOICES, default=Upload.VISIBILITY_PUBLIC)

    def validate(self, attrs):
        content_type = attrs['content_type']
        size = attrs['size']

        if content_type in ALLOWED_IMAGE_CONTENT_TYPES:
            attrs['kind'] = Upload.KIND_IMAGE
            if size > settings.UPLOADS_MAX_IMAGE_SIZE_BYTES:
                raise serializers.ValidationError(
                    f'La imagen excede el máximo de {settings.UPLOADS_MAX_IMAGE_SIZE_BYTES} bytes.',
                )
        elif content_type in ALLOWED_VIDEO_CONTENT_TYPES:
            attrs['kind'] = Upload.KIND_VIDEO
            if size > settings.UPLOADS_MAX_VIDEO_SIZE_BYTES:
                raise serializers.ValidationError(
                    f'El video excede el máximo de {settings.UPLOADS_MAX_VIDEO_SIZE_BYTES} bytes.',
                )
        elif content_type in ALLOWED_DOCUMENT_CONTENT_TYPES:
            attrs['kind'] = Upload.KIND_DOCUMENT
            if size > settings.UPLOADS_MAX_DOCUMENT_SIZE_BYTES:
                raise serializers.ValidationError(
                    f'El documento excede el máximo de {settings.UPLOADS_MAX_DOCUMENT_SIZE_BYTES} bytes.',
                )
        else:
            raise serializers.ValidationError('Tipo de archivo no permitido.')

        bucket = _bucket_for_visibility(attrs['visibility'])
        if not bucket:
            raise serializers.ValidationError('El bucket privado de R2 no está configurado (R2_PRIVATE_BUCKET_NAME).')
        attrs['bucket'] = bucket

        return attrs


class CompletedPartSerializer(serializers.Serializer):
    """Una parte ya subida: el número de parte y el ETag que devolvió R2 en el PUT."""

    part_number = serializers.IntegerField(min_value=1)
    etag = serializers.CharField(max_length=255)


class CompleteMultipartUploadSerializer(serializers.Serializer):
    """Body de POST /complete/: qué Upload cerrar y la lista de partes subidas."""

    id = serializers.IntegerField()
    parts = CompletedPartSerializer(many=True)


class ConfirmUploadSerializer(serializers.Serializer):
    id = serializers.IntegerField()


class AbortUploadSerializer(serializers.Serializer):
    id = serializers.IntegerField()
