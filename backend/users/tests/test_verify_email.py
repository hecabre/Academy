from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse

from users.models import EmailVerificationCode
from users.tests.base import ThrottledAPITestCase

User = get_user_model()


class VerifyEmailViewTests(ThrottledAPITestCase):
    def setUp(self):
        super().setUp()
        self.url = reverse('verify-email')
        self.user = User.objects.create_user(
            email='verify@example.com', first_name='Verify', last_name='Me',
            phone='5555555555', password='S3guraP4ssw0rd!',
        )
        self.code = EmailVerificationCode.objects.create(
            user=self.user, code='482913', purpose=EmailVerificationCode.PURPOSE_EMAIL_VERIFICATION,
        )

    @patch('users.serializers.send_welcome_email_task.delay')
    def test_codigo_valido_verifica_usuario_y_envia_bienvenida(self, mock_delay):
        response = self.client.post(self.url, {'email': self.user.email, 'code': '482913'}, format='json')

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        self.code.refresh_from_db()
        self.assertTrue(self.user.is_verified)
        self.assertTrue(self.code.is_used)
        mock_delay.assert_called_once_with(self.user.id)

    @patch('users.serializers.send_welcome_email_task.delay')
    def test_codigo_incorrecto_falla(self, mock_delay):
        response = self.client.post(self.url, {'email': self.user.email, 'code': '000000'}, format='json')

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_verified)
        mock_delay.assert_not_called()

    @patch('users.serializers.send_welcome_email_task.delay')
    def test_usuario_ya_verificado_es_rechazado(self, mock_delay):
        self.user.is_verified = True
        self.user.save(update_fields=['is_verified'])

        response = self.client.post(self.url, {'email': self.user.email, 'code': '482913'}, format='json')

        self.assertEqual(response.status_code, 400)
        mock_delay.assert_not_called()


class ResendCodeViewTests(ThrottledAPITestCase):
    def setUp(self):
        super().setUp()
        self.url = reverse('resend-code')
        self.user = User.objects.create_user(
            email='resend@example.com', first_name='Resend', last_name='Me',
            phone='5555555555', password='S3guraP4ssw0rd!',
        )

    @patch('users.serializers.send_verification_email')
    def test_reenvio_crea_nuevo_codigo(self, mock_send):
        response = self.client.post(self.url, {'email': self.user.email}, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(EmailVerificationCode.objects.filter(user=self.user).count(), 1)
        mock_send.assert_called_once()

    @patch('users.serializers.send_verification_email')
    def test_reenvio_con_email_desconocido_no_filtra_informacion(self, mock_send):
        """Responde 200 igual que con un email registrado, para no permitir
        enumerar qué cuentas existen (mismo criterio que
        PasswordResetRequestSerializer)."""
        response = self.client.post(self.url, {'email': 'nobody@example.com'}, format='json')

        self.assertEqual(response.status_code, 200)
        mock_send.assert_not_called()
