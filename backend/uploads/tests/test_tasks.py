from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from uploads.models import Upload
from uploads.tasks import transcode_video_task, validate_upload_task
from uploads.validation import ValidationError

User = get_user_model()


class ValidateUploadTaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='admin@example.com', first_name='A', last_name='B', phone='1', password='S3guraP4ssw0rd!',
        )
        self.upload = Upload.objects.create(
            user=self.user, key='courses/img.png', folder='courses', kind=Upload.KIND_IMAGE,
            content_type='image/png', declared_size=10, bucket='test-bucket', status=Upload.STATUS_VALIDATING,
        )

    @patch('uploads.tasks.validate_upload')
    def test_confirma_cuando_pasa_la_validacion(self, mock_validate):
        mock_validate.return_value = None

        validate_upload_task(self.upload.id)

        self.upload.refresh_from_db()
        self.assertEqual(self.upload.status, Upload.STATUS_CONFIRMED)

    @patch('uploads.tasks.r2_client.delete_object')
    @patch('uploads.tasks.validate_upload')
    def test_rechaza_y_borra_el_objeto_cuando_falla(self, mock_validate, mock_delete):
        mock_validate.side_effect = ValidationError('la imagen mide demasiado')

        validate_upload_task(self.upload.id)

        mock_delete.assert_called_once_with('test-bucket', 'courses/img.png')
        self.upload.refresh_from_db()
        self.assertEqual(self.upload.status, Upload.STATUS_REJECTED)
        self.assertIn('mide demasiado', self.upload.rejection_reason)

    @patch('uploads.tasks.validate_upload')
    def test_noop_si_el_upload_no_existe(self, mock_validate):
        validate_upload_task(999999)

        mock_validate.assert_not_called()

    @patch('uploads.tasks.transcode_video_task.delay')
    @patch('uploads.tasks.validate_upload')
    def test_confirmar_un_video_encola_el_transcode_a_hls(self, mock_validate, mock_transcode_delay):
        mock_validate.return_value = None
        video = Upload.objects.create(
            user=self.user, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=10, bucket='test-bucket', status=Upload.STATUS_VALIDATING,
        )

        validate_upload_task(video.id)

        video.refresh_from_db()
        self.assertEqual(video.status, Upload.STATUS_CONFIRMED)
        self.assertEqual(video.hls_status, Upload.HLS_STATUS_PENDING)
        mock_transcode_delay.assert_called_once_with(video.id)

    @patch('uploads.tasks.transcode_video_task.delay')
    def test_confirmar_una_imagen_no_encola_transcode(self, mock_transcode_delay):
        with patch('uploads.tasks.validate_upload', return_value=None):
            validate_upload_task(self.upload.id)

        mock_transcode_delay.assert_not_called()


class TranscodeVideoTaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='admin2@example.com', first_name='A', last_name='B', phone='1', password='S3guraP4ssw0rd!',
        )
        self.video = Upload.objects.create(
            user=self.user, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=10, bucket='test-bucket',
            status=Upload.STATUS_CONFIRMED, hls_status=Upload.HLS_STATUS_PENDING,
        )

    @patch('uploads.tasks.transcode_to_hls')
    def test_marca_listo_cuando_el_transcode_funciona(self, mock_transcode):
        transcode_video_task(self.video.id)

        mock_transcode.assert_called_once_with(self.video)
        self.video.refresh_from_db()
        self.assertEqual(self.video.hls_status, Upload.HLS_STATUS_READY)

    def test_noop_si_el_upload_no_existe(self):
        transcode_video_task(999999)  # no debe reventar
