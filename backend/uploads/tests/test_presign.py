from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from uploads.models import Upload

User = get_user_model()

PUBLIC_BUCKET = 'test-academy-r2'
PRIVATE_BUCKET = 'test-academy-r2-private'


def make_admin(email='admin@example.com'):
    return User.objects.create_superuser(
        email=email, first_name='Admin', last_name='Root', phone='5555555555', password='S3guraP4ssw0rd!',
    )


def make_student(email='student@example.com'):
    return User.objects.create_user(
        email=email, first_name='Est', last_name='Diante', phone='5555555555',
        password='S3guraP4ssw0rd!', is_verified=True,
    )


@override_settings(R2_BUCKET_NAME=PUBLIC_BUCKET, R2_PRIVATE_BUCKET_NAME=PRIVATE_BUCKET)
class PresignedUploadViewTests(APITestCase):
    def setUp(self):
        self.url = reverse('presign-upload')
        self.image_payload = {
            'filename': 'foto.png', 'content_type': 'image/png', 'size': 1024, 'folder': 'courses',
        }

    def test_requiere_autenticacion(self):
        response = self.client.post(self.url, self.image_payload, format='json')
        self.assertEqual(response.status_code, 401)

    def test_usuario_no_admin_es_rechazado(self):
        self.client.force_authenticate(make_student())
        response = self.client.post(self.url, self.image_payload, format='json')
        self.assertEqual(response.status_code, 403)

    def test_rechaza_content_type_no_permitido(self):
        self.client.force_authenticate(make_admin())
        response = self.client.post(
            self.url, {'filename': 'x.exe', 'content_type': 'application/x-msdownload', 'size': 10}, format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_rechaza_imagen_que_excede_tamano_maximo(self):
        self.client.force_authenticate(make_admin())
        payload = {**self.image_payload, 'size': 30 * 1024 * 1024}
        response = self.client.post(self.url, payload, format='json')
        self.assertEqual(response.status_code, 400)

    def test_rechaza_video_que_excede_tamano_maximo(self):
        self.client.force_authenticate(make_admin())
        payload = {'filename': 'v.mp4', 'content_type': 'video/mp4', 'size': 40 * 1024 * 1024 * 1024}
        response = self.client.post(self.url, payload, format='json')
        self.assertEqual(response.status_code, 400)

    @override_settings(R2_PRIVATE_BUCKET_NAME='')
    def test_rechaza_visibility_privada_sin_bucket_privado_configurado(self):
        self.client.force_authenticate(make_admin())
        payload = {**self.image_payload, 'visibility': 'private'}
        response = self.client.post(self.url, payload, format='json')
        self.assertEqual(response.status_code, 400)

    @patch('uploads.views.r2_client.generate_presigned_put')
    @patch('uploads.views.r2_client.build_object_key')
    def test_imagen_publica_devuelve_url_put_simple(self, mock_build_key, mock_presign):
        mock_build_key.return_value = 'courses/uuid-foto.png'
        mock_presign.return_value = 'https://r2.example.com/signed-put-url'

        self.client.force_authenticate(make_admin())
        response = self.client.post(self.url, self.image_payload, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['upload_url'], 'https://r2.example.com/signed-put-url')
        self.assertEqual(response.data['key'], 'courses/uuid-foto.png')
        mock_presign.assert_called_once_with(PUBLIC_BUCKET, 'courses/uuid-foto.png', 'image/png')

        upload = Upload.objects.get(id=response.data['id'])
        self.assertEqual(upload.kind, Upload.KIND_IMAGE)
        self.assertEqual(upload.status, Upload.STATUS_PENDING)
        self.assertEqual(upload.visibility, Upload.VISIBILITY_PUBLIC)
        self.assertEqual(upload.bucket, PUBLIC_BUCKET)

    @patch('uploads.views.r2_client.generate_presigned_put')
    @patch('uploads.views.r2_client.build_object_key')
    def test_documento_pdf_devuelve_url_put_simple(self, mock_build_key, mock_presign):
        mock_build_key.return_value = 'materials/uuid-manual.pdf'
        mock_presign.return_value = 'https://r2.example.com/signed-put-url'

        self.client.force_authenticate(make_admin())
        payload = {
            'filename': 'manual.pdf', 'content_type': 'application/pdf', 'size': 1024, 'folder': 'materials',
        }
        response = self.client.post(self.url, payload, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['upload_url'], 'https://r2.example.com/signed-put-url')

        upload = Upload.objects.get(id=response.data['id'])
        self.assertEqual(upload.kind, Upload.KIND_DOCUMENT)
        self.assertEqual(upload.status, Upload.STATUS_PENDING)

    @patch('uploads.views.r2_client.generate_presigned_put')
    @patch('uploads.views.r2_client.build_object_key')
    def test_video_privado_usa_el_bucket_privado(self, mock_build_key, mock_presign):
        mock_build_key.return_value = 'courses/uuid-foto.png'
        mock_presign.return_value = 'https://r2.example.com/signed-put-url'

        self.client.force_authenticate(make_admin())
        payload = {**self.image_payload, 'visibility': 'private'}
        response = self.client.post(self.url, payload, format='json')

        self.assertEqual(response.status_code, 200)
        mock_presign.assert_called_once_with(PRIVATE_BUCKET, 'courses/uuid-foto.png', 'image/png')

        upload = Upload.objects.get(id=response.data['id'])
        self.assertEqual(upload.visibility, Upload.VISIBILITY_PRIVATE)
        self.assertEqual(upload.bucket, PRIVATE_BUCKET)

    @patch('uploads.views.r2_client.generate_presigned_upload_part')
    @patch('uploads.views.r2_client.create_multipart_upload')
    @patch('uploads.views.r2_client.build_object_key')
    def test_video_devuelve_multipart_con_varias_partes(self, mock_build_key, mock_create_mp, mock_presign_part):
        mock_build_key.return_value = 'courses/uuid-video.mp4'
        mock_create_mp.return_value = 'mp-upload-id-123'
        mock_presign_part.side_effect = (
            lambda bucket, key, upload_id, part_number: f'https://r2.example.com/part-{part_number}'
        )

        self.client.force_authenticate(make_admin())
        payload = {
            'filename': 'video.mp4', 'content_type': 'video/mp4',
            'size': 250 * 1024 * 1024,  # 250MB / 100MB por parte -> 3 partes
        }
        response = self.client.post(self.url, payload, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['multipart_upload_id'], 'mp-upload-id-123')
        self.assertEqual(len(response.data['parts']), 3)
        self.assertEqual(response.data['parts'][0]['part_number'], 1)
        self.assertEqual(response.data['parts'][0]['url'], 'https://r2.example.com/part-1')
        mock_create_mp.assert_called_once_with(PUBLIC_BUCKET, 'courses/uuid-video.mp4', 'video/mp4')

        upload = Upload.objects.get(id=response.data['id'])
        self.assertEqual(upload.kind, Upload.KIND_VIDEO)
        self.assertEqual(upload.status, Upload.STATUS_UPLOADING)
        self.assertEqual(upload.multipart_upload_id, 'mp-upload-id-123')


@override_settings(R2_BUCKET_NAME=PUBLIC_BUCKET, R2_PRIVATE_BUCKET_NAME=PRIVATE_BUCKET)
class ConfirmUploadViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_authenticate(self.admin)
        self.upload = Upload.objects.create(
            user=self.admin, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=1024, bucket=PUBLIC_BUCKET, status=Upload.STATUS_PENDING,
        )
        self.url = reverse('confirm-upload')

    @patch('uploads.views.validate_upload_task.delay')
    def test_encola_la_validacion_y_marca_validating(self, mock_delay):
        response = self.client.post(self.url, {'id': self.upload.id}, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], Upload.STATUS_VALIDATING)
        mock_delay.assert_called_once_with(self.upload.id)
        self.upload.refresh_from_db()
        self.assertEqual(self.upload.status, Upload.STATUS_VALIDATING)

    def test_404_si_el_upload_no_es_del_usuario(self):
        other_admin = make_admin(email='otro@example.com')
        self.client.force_authenticate(other_admin)

        response = self.client.post(self.url, {'id': self.upload.id}, format='json')

        self.assertEqual(response.status_code, 404)

    @patch('uploads.views.validate_upload_task.delay')
    def test_documento_tambien_se_puede_confirmar(self, mock_delay):
        document = Upload.objects.create(
            user=self.admin, key='materials/manual.pdf', folder='materials', kind=Upload.KIND_DOCUMENT,
            content_type='application/pdf', declared_size=1024, bucket=PUBLIC_BUCKET, status=Upload.STATUS_PENDING,
        )

        response = self.client.post(self.url, {'id': document.id}, format='json')

        self.assertEqual(response.status_code, 200)
        mock_delay.assert_called_once_with(document.id)


@override_settings(R2_BUCKET_NAME=PUBLIC_BUCKET, R2_PRIVATE_BUCKET_NAME=PRIVATE_BUCKET)
class CompleteMultipartUploadViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_authenticate(self.admin)
        self.upload = Upload.objects.create(
            user=self.admin, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=200 * 1024 * 1024, bucket=PUBLIC_BUCKET,
            multipart_upload_id='mp-id', status=Upload.STATUS_UPLOADING,
        )
        self.url = reverse('complete-upload')
        self.payload = {'id': self.upload.id, 'parts': [{'part_number': 1, 'etag': '"abc"'}]}

    @patch('uploads.views.validate_upload_task.delay')
    @patch('uploads.views.r2_client.complete_multipart_upload')
    def test_completa_multipart_y_encola_la_validacion(self, mock_complete, mock_delay):
        response = self.client.post(self.url, self.payload, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], Upload.STATUS_VALIDATING)
        mock_complete.assert_called_once_with(
            PUBLIC_BUCKET, 'courses/video.mp4', 'mp-id', [{'part_number': 1, 'etag': '"abc"'}],
        )
        mock_delay.assert_called_once_with(self.upload.id)
        self.upload.refresh_from_db()
        self.assertEqual(self.upload.status, Upload.STATUS_VALIDATING)


@override_settings(R2_BUCKET_NAME=PUBLIC_BUCKET, R2_PRIVATE_BUCKET_NAME=PRIVATE_BUCKET)
class AbortUploadViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_authenticate(self.admin)
        self.url = reverse('abort-upload')

    @patch('uploads.views.r2_client.abort_multipart_upload')
    def test_aborta_multipart_de_video(self, mock_abort):
        upload = Upload.objects.create(
            user=self.admin, key='courses/v.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=10, bucket=PUBLIC_BUCKET, multipart_upload_id='mp-id',
            status=Upload.STATUS_UPLOADING,
        )

        response = self.client.post(self.url, {'id': upload.id}, format='json')

        self.assertEqual(response.status_code, 200)
        mock_abort.assert_called_once_with(PUBLIC_BUCKET, 'courses/v.mp4', 'mp-id')
        upload.refresh_from_db()
        self.assertEqual(upload.status, Upload.STATUS_ABORTED)

    @patch('uploads.views.r2_client.delete_object')
    def test_aborta_imagen_borrando_el_objeto(self, mock_delete):
        upload = Upload.objects.create(
            user=self.admin, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=10, bucket=PUBLIC_BUCKET, status=Upload.STATUS_PENDING,
        )

        response = self.client.post(self.url, {'id': upload.id}, format='json')

        self.assertEqual(response.status_code, 200)
        mock_delete.assert_called_once_with(PUBLIC_BUCKET, 'courses/img.png')
        upload.refresh_from_db()
        self.assertEqual(upload.status, Upload.STATUS_ABORTED)


@override_settings(R2_BUCKET_NAME=PUBLIC_BUCKET, R2_PRIVATE_BUCKET_NAME=PRIVATE_BUCKET)
class UploadStatusViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_authenticate(self.admin)

    def test_muestra_public_url_cuando_esta_confirmado_y_es_publico(self):
        upload = Upload.objects.create(
            user=self.admin, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=10, bucket=PUBLIC_BUCKET, status=Upload.STATUS_CONFIRMED,
        )

        response = self.client.get(reverse('upload-status', args=[upload.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], Upload.STATUS_CONFIRMED)
        self.assertIn('courses/img.png', response.data['public_url'])

    def test_no_incluye_url_cuando_es_privado(self):
        upload = Upload.objects.create(
            user=self.admin, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=10, bucket=PRIVATE_BUCKET,
            visibility=Upload.VISIBILITY_PRIVATE, status=Upload.STATUS_CONFIRMED,
        )

        response = self.client.get(reverse('upload-status', args=[upload.id]))

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('public_url', response.data)

    def test_muestra_motivo_cuando_esta_rechazado(self):
        upload = Upload.objects.create(
            user=self.admin, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=10, bucket=PUBLIC_BUCKET, status=Upload.STATUS_REJECTED,
            rejection_reason='dimensiones fuera de rango',
        )

        response = self.client.get(reverse('upload-status', args=[upload.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['detail'], 'dimensiones fuera de rango')

    def test_404_para_upload_de_otro_usuario(self):
        other_admin = make_admin(email='otro2@example.com')
        upload = Upload.objects.create(
            user=other_admin, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=10, bucket=PUBLIC_BUCKET, status=Upload.STATUS_CONFIRMED,
        )

        response = self.client.get(reverse('upload-status', args=[upload.id]))

        self.assertEqual(response.status_code, 404)


@override_settings(
    R2_BUCKET_NAME=PUBLIC_BUCKET, R2_PRIVATE_BUCKET_NAME=PRIVATE_BUCKET, UPLOADS_PLAYBACK_URL_EXPIRES_IN=600,
)
class PlaybackUrlViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.client.force_authenticate(self.admin)

    @patch('uploads.views.r2_client.generate_presigned_get')
    def test_genera_url_firmada_para_contenido_privado_confirmado(self, mock_presign):
        mock_presign.return_value = 'https://r2.example.com/signed-get-url'
        upload = Upload.objects.create(
            user=self.admin, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=10, bucket=PRIVATE_BUCKET,
            visibility=Upload.VISIBILITY_PRIVATE, status=Upload.STATUS_CONFIRMED,
        )

        response = self.client.get(reverse('upload-playback-url', args=[upload.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['playback_url'], 'https://r2.example.com/signed-get-url')
        self.assertEqual(response.data['expires_in'], 600)
        mock_presign.assert_called_once_with(PRIVATE_BUCKET, 'courses/video.mp4', expires_in=600)

    def test_404_para_contenido_publico(self):
        upload = Upload.objects.create(
            user=self.admin, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=10, bucket=PUBLIC_BUCKET, status=Upload.STATUS_CONFIRMED,
        )

        response = self.client.get(reverse('upload-playback-url', args=[upload.id]))

        self.assertEqual(response.status_code, 404)

    def test_404_si_todavia_no_esta_confirmado(self):
        upload = Upload.objects.create(
            user=self.admin, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=10, bucket=PRIVATE_BUCKET,
            visibility=Upload.VISIBILITY_PRIVATE, status=Upload.STATUS_VALIDATING,
        )

        response = self.client.get(reverse('upload-playback-url', args=[upload.id]))

        self.assertEqual(response.status_code, 404)
