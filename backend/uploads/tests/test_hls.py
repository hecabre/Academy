from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from uploads.hls import RENDITION_LADDER, _renditions_for, transcode_to_hls
from uploads.models import Upload

User = get_user_model()


class RenditionsForTests(TestCase):
    """No se sube de escala: solo se generan las variantes que caben en la
    resolución original, y si ni la más chica cabe, se genera esa igual."""

    def test_video_1080_genera_las_cuatro_variantes(self):
        names = [r[0] for r in _renditions_for(1080)]
        self.assertEqual(names, ['360p', '480p', '720p', '1080p'])

    def test_video_480_no_genera_720_ni_1080(self):
        names = [r[0] for r in _renditions_for(480)]
        self.assertEqual(names, ['360p', '480p'])

    def test_video_muy_chico_genera_solo_360(self):
        names = [r[0] for r in _renditions_for(240)]
        self.assertEqual(names, ['360p'])


class TranscodeToHlsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='admin@example.com', first_name='A', last_name='B', phone='1', password='S3guraP4ssw0rd!',
        )
        self.upload = Upload.objects.create(
            user=self.user, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
            content_type='video/mp4', declared_size=10, bucket='academy-r2-private',
            status=Upload.STATUS_CONFIRMED,
        )

    @patch('uploads.hls.r2_client.put_object')
    @patch('uploads.hls.r2_client.generate_presigned_get', return_value='https://r2.example.com/signed-get')
    @patch('uploads.hls._encode_rendition')
    @patch('uploads.hls._probe_height', return_value=720)
    def test_sube_una_variante_por_resolucion_que_cabe_y_el_master(
        self, mock_probe, mock_encode, mock_presign, mock_put,
    ):
        # `_encode_rendition` en la práctica llama a ffmpeg y deja archivos
        # en `rendition_dir`; acá los simulamos directamente para no
        # depender de un binario real en el test.
        def fake_encode(source_url, name, height, video_bitrate, audio_bitrate, rendition_dir):
            import os
            with open(os.path.join(rendition_dir, 'playlist.m3u8'), 'w') as f:
                f.write('#EXTM3U\nsegment_000.ts\n')
            with open(os.path.join(rendition_dir, 'segment_000.ts'), 'wb') as f:
                f.write(b'fake-segment')

        mock_encode.side_effect = fake_encode

        transcode_to_hls(self.upload)

        mock_probe.assert_called_once_with('https://r2.example.com/signed-get')
        # 720p cabe en un original de 720p, pero no 1080p.
        encoded_names = {call.args[1] for call in mock_encode.call_args_list}
        self.assertEqual(encoded_names, {'360p', '480p', '720p'})

        put_keys = [call.args[1] for call in mock_put.call_args_list]
        self.assertIn(f'hls/{self.upload.id}/master.m3u8', put_keys)
        self.assertIn(f'hls/{self.upload.id}/360p/playlist.m3u8', put_keys)
        self.assertIn(f'hls/{self.upload.id}/720p/segment_000.ts', put_keys)
        self.assertNotIn(f'hls/{self.upload.id}/1080p/playlist.m3u8', put_keys)

        master_call = next(call for call in mock_put.call_args_list if call.args[1].endswith('master.m3u8'))
        master_body = master_call.args[2].decode('utf-8')
        self.assertIn('#EXTM3U', master_body)
        self.assertIn('360p/playlist.m3u8', master_body)
        self.assertIn('720p/playlist.m3u8', master_body)
        self.assertNotIn('1080p/playlist.m3u8', master_body)


class RenditionLadderCoversRequestedQualitiesTests(TestCase):
    def test_incluye_360_480_720_y_1080(self):
        names = {r[0] for r in RENDITION_LADDER}
        self.assertEqual(names, {'360p', '480p', '720p', '1080p'})
