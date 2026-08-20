import io
import json
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from PIL import Image

from uploads.models import Upload
from uploads.validation import ValidationError, validate_document, validate_image, validate_video

User = get_user_model()


def make_png_bytes(width, height):
    buffer = io.BytesIO()
    Image.new('RGB', (width, height), color='red').save(buffer, format='PNG')
    return buffer.getvalue()


class ValidateImageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='admin@example.com', first_name='A', last_name='B',
            phone='1', password='S3guraP4ssw0rd!',
        )
        self.upload = Upload.objects.create(
            user=self.user, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=1024,
        )

    @patch('uploads.validation.requests.get')
    @patch('uploads.validation.r2_client.head_object')
    def test_acepta_imagen_dentro_de_los_limites(self, mock_head, mock_get):
        content = make_png_bytes(1920, 1080)
        mock_head.return_value = {'ContentLength': len(content)}
        mock_get.return_value = MagicMock(content=content, raise_for_status=lambda: None)

        validate_image(self.upload)  # no debe lanzar

    @patch('uploads.validation.requests.get')
    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_imagen_que_excede_las_dimensiones(self, mock_head, mock_get):
        content = make_png_bytes(3000, 2000)
        mock_head.return_value = {'ContentLength': len(content)}
        mock_get.return_value = MagicMock(content=content, raise_for_status=lambda: None)

        with self.assertRaises(ValidationError):
            validate_image(self.upload)

    @patch('uploads.validation.requests.get')
    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_archivo_con_firma_invalida(self, mock_head, mock_get):
        content = b'esto no es una imagen'
        mock_head.return_value = {'ContentLength': len(content)}
        mock_get.return_value = MagicMock(content=content, raise_for_status=lambda: None)

        with self.assertRaises(ValidationError):
            validate_image(self.upload)

    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_por_tamano_aunque_no_llegue_a_descargar(self, mock_head):
        with override_settings(UPLOADS_MAX_IMAGE_SIZE_BYTES=100):
            mock_head.return_value = {'ContentLength': 200}
            with self.assertRaises(ValidationError):
                validate_image(self.upload)


class ValidateVideoTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='admin2@example.com', first_name='A', last_name='B',
            phone='1', password='S3guraP4ssw0rd!',
        )
        self.upload = Upload.objects.create(
            user=self.user, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=1024,
        )

    def _ffprobe_output(self, width, height, duration):
        return json.dumps({
            'streams': [{'width': width, 'height': height}],
            'format': {'duration': str(duration)},
        })

    @patch('uploads.validation.subprocess.run')
    @patch('uploads.validation.r2_client.get_object_range')
    @patch('uploads.validation.r2_client.head_object')
    def test_acepta_video_4k_dentro_de_limites(self, mock_head, mock_range, mock_run):
        mock_head.return_value = {'ContentLength': 1024}
        mock_range.return_value = b'\x00\x00\x00\x18ftypmp42'
        mock_run.return_value = MagicMock(stdout=self._ffprobe_output(3840, 2160, 7200), returncode=0)

        validate_video(self.upload)  # no debe lanzar

    @patch('uploads.validation.subprocess.run')
    @patch('uploads.validation.r2_client.get_object_range')
    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_video_que_excede_4k(self, mock_head, mock_range, mock_run):
        mock_head.return_value = {'ContentLength': 1024}
        mock_range.return_value = b'\x00\x00\x00\x18ftypmp42'
        mock_run.return_value = MagicMock(stdout=self._ffprobe_output(7680, 4320, 60), returncode=0)

        with self.assertRaises(ValidationError):
            validate_video(self.upload)

    @patch('uploads.validation.r2_client.get_object_range')
    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_archivo_que_no_es_mp4(self, mock_head, mock_range):
        mock_head.return_value = {'ContentLength': 1024}
        mock_range.return_value = b'not an mp4 header'

        with self.assertRaises(ValidationError):
            validate_video(self.upload)

    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_por_tamano_aunque_no_llegue_a_revisar_firma(self, mock_head):
        with override_settings(UPLOADS_MAX_VIDEO_SIZE_BYTES=100):
            mock_head.return_value = {'ContentLength': 200}
            with self.assertRaises(ValidationError):
                validate_video(self.upload)


class ValidatePrivateVideoTests(TestCase):
    """Un video del bucket privado no tiene URL pública: la validación debe
    leerlo con una URL firmada temporal en vez de la URL pública."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='admin3@example.com', first_name='A', last_name='B',
            phone='1', password='S3guraP4ssw0rd!',
        )
        self.upload = Upload.objects.create(
            user=self.user, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=1024, bucket='academy-r2-private',
            visibility=Upload.VISIBILITY_PRIVATE,
        )

    @patch('uploads.validation.subprocess.run')
    @patch('uploads.validation.r2_client.generate_presigned_get')
    @patch('uploads.validation.r2_client.get_object_range')
    @patch('uploads.validation.r2_client.head_object')
    def test_usa_url_firmada_en_vez_de_la_publica(self, mock_head, mock_range, mock_presign_get, mock_run):
        mock_head.return_value = {'ContentLength': 1024}
        mock_range.return_value = b'\x00\x00\x00\x18ftypmp42'
        mock_presign_get.return_value = 'https://r2.example.com/signed-get-url'
        mock_run.return_value = MagicMock(
            stdout=json.dumps({'streams': [{'width': 1920, 'height': 1080}], 'format': {'duration': '60'}}),
            returncode=0,
        )

        from uploads.validation import validate_video
        validate_video(self.upload)

        mock_presign_get.assert_called_once_with('academy-r2-private', 'courses/video.mp4', expires_in=900)
        called_url = mock_run.call_args[0][0][-1]
        self.assertEqual(called_url, 'https://r2.example.com/signed-get-url')


class ValidateDocumentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='admin4@example.com', first_name='A', last_name='B',
            phone='1', password='S3guraP4ssw0rd!',
        )
        self.upload = Upload.objects.create(
            user=self.user, key='materials/manual.pdf', folder='materials', kind=Upload.KIND_DOCUMENT,
            content_type='application/pdf', declared_size=1024, bucket='academy-r2',
        )

    @patch('uploads.validation.r2_client.get_object_range')
    @patch('uploads.validation.r2_client.head_object')
    def test_acepta_pdf_valido(self, mock_head, mock_range):
        mock_head.return_value = {'ContentLength': 1024}
        mock_range.return_value = b'%PDF-1.4'

        validate_document(self.upload)  # no debe lanzar

    @patch('uploads.validation.r2_client.get_object_range')
    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_archivo_que_no_es_pdf(self, mock_head, mock_range):
        mock_head.return_value = {'ContentLength': 1024}
        mock_range.return_value = b'no es un pdf'

        with self.assertRaises(ValidationError):
            validate_document(self.upload)

    @patch('uploads.validation.r2_client.head_object')
    def test_rechaza_por_tamano(self, mock_head):
        with override_settings(UPLOADS_MAX_DOCUMENT_SIZE_BYTES=100):
            mock_head.return_value = {'ContentLength': 200}
            with self.assertRaises(ValidationError):
                validate_document(self.upload)
