from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings

from users import mailer_client


@override_settings(MAIL_SERVICE_URL='http://mailer:3000/', MAILER_API_KEY='test-api-key')
class MailerClientTests(TestCase):
    @patch('users.mailer_client.requests.post')
    def test_enviar_codigo_verificacion_envia_payload_esperado(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200)

        mailer_client.send_verification_code('user@example.com', '482913')

        mock_post.assert_called_once_with(
            'http://mailer:3000/mailer/code',
            json={'email': 'user@example.com', 'code': 482913},
            headers={'mailer-api-key': 'test-api-key'},
            timeout=10,
        )

    @patch('users.mailer_client.requests.post')
    def test_enviar_correo_bienvenida_envia_payload_esperado(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200)

        mailer_client.send_welcome_email('user@example.com', 'Test User')

        mock_post.assert_called_once_with(
            'http://mailer:3000/mailer/welcome',
            json={'email': 'user@example.com', 'name': 'Test User'},
            headers={'mailer-api-key': 'test-api-key'},
            timeout=10,
        )

    @patch('users.mailer_client.requests.post')
    def test_enviar_alerta_login_envia_payload_esperado(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200)

        mailer_client.send_login_alert('user@example.com', 'Test User', '2026-01-01 00:00:00 UTC', '1.2.3.4', 'pytest-agent')

        mock_post.assert_called_once_with(
            'http://mailer:3000/mailer/login-alert',
            json={
                'email': 'user@example.com',
                'name': 'Test User',
                'when': '2026-01-01 00:00:00 UTC',
                'ip': '1.2.3.4',
                'userAgent': 'pytest-agent',
            },
            headers={'mailer-api-key': 'test-api-key'},
            timeout=10,
        )

    @patch('users.mailer_client.requests.post')
    def test_enviar_recordatorio_sesion_en_vivo_envia_payload_esperado(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200)

        mailer_client.send_live_session_reminder(
            email='user@example.com', name='Test User', course_name='Facebook Ads',
            local_date='05/03/2026', local_time='13:00', timezone_label='America/Bogota',
        )

        mock_post.assert_called_once_with(
            'http://mailer:3000/mailer/live-session-reminder',
            json={
                'email': 'user@example.com',
                'name': 'Test User',
                'courseName': 'Facebook Ads',
                'localDate': '05/03/2026',
                'localTime': '13:00',
                'timezoneLabel': 'America/Bogota',
            },
            headers={'mailer-api-key': 'test-api-key'},
            timeout=10,
        )

    @patch('users.mailer_client.requests.post')
    def test_lanza_error_si_la_respuesta_falla(self, mock_post):
        response = MagicMock()
        response.raise_for_status.side_effect = Exception('boom')
        mock_post.return_value = response

        with self.assertRaises(Exception):
            mailer_client.send_verification_code('user@example.com', '111111')
