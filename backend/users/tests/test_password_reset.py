from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import EmailVerificationCode
from users.tests.base import ThrottledAPITestCase

User = get_user_model()


class PasswordResetFlowTests(ThrottledAPITestCase):
    def setUp(self):
        super().setUp()
        self.request_url = reverse('password-reset')
        self.confirm_url = reverse('password-reset-confirm')
        self.user = User.objects.create_user(
            email='reset@example.com', first_name='Reset', last_name='Me',
            phone='5555555555', password='OldP4ssw0rd!', is_verified=True,
        )

    @patch('users.serializers.send_password_reset_email')
    def test_solicitar_reset_crea_codigo_para_usuario_existente(self, mock_send):
        response = self.client.post(self.request_url, {'email': self.user.email}, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            EmailVerificationCode.objects.filter(
                user=self.user, purpose=EmailVerificationCode.PURPOSE_PASSWORD_RESET,
            ).count(),
            1,
        )
        mock_send.assert_called_once()

    @patch('users.serializers.send_password_reset_email')
    def test_solicitar_reset_con_email_desconocido_no_filtra_informacion(self, mock_send):
        response = self.client.post(self.request_url, {'email': 'nobody@example.com'}, format='json')

        self.assertEqual(response.status_code, 200)
        mock_send.assert_not_called()

    @patch('users.serializers.send_password_reset_email')
    def test_confirmar_cambia_password_con_codigo_valido(self, mock_send):
        self.client.post(self.request_url, {'email': self.user.email}, format='json')
        code = EmailVerificationCode.objects.get(
            user=self.user, purpose=EmailVerificationCode.PURPOSE_PASSWORD_RESET,
        )

        response = self.client.post(self.confirm_url, {
            'email': self.user.email,
            'code': code.code,
            'new_password': 'NewP4ssw0rd!',
        }, format='json')

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()
        code.refresh_from_db()
        self.assertTrue(self.user.check_password('NewP4ssw0rd!'))
        self.assertTrue(code.is_used)

    @patch('users.serializers.send_password_reset_email')
    def test_confirmar_rechaza_codigo_incorrecto(self, mock_send):
        response = self.client.post(self.confirm_url, {
            'email': self.user.email,
            'code': '000000',
            'new_password': 'NewP4ssw0rd!',
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OldP4ssw0rd!'))

    @patch('users.serializers.send_password_reset_email')
    def test_confirmar_codigo_es_de_un_solo_uso(self, mock_send):
        self.client.post(self.request_url, {'email': self.user.email}, format='json')
        code = EmailVerificationCode.objects.get(
            user=self.user, purpose=EmailVerificationCode.PURPOSE_PASSWORD_RESET,
        )
        payload = {'email': self.user.email, 'code': code.code, 'new_password': 'NewP4ssw0rd!'}

        first = self.client.post(self.confirm_url, payload, format='json')
        second = self.client.post(self.confirm_url, payload, format='json')

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)

    @patch('users.serializers.send_password_reset_email')
    def test_confirmar_reset_invalida_las_sesiones_abiertas(self, mock_send):
        """Si alguien más tenía una sesión abierta (token robado, dispositivo
        perdido), cambiar la contraseña debe expulsarlo también."""
        stolen_refresh = RefreshToken.for_user(self.user)
        stolen_jti = stolen_refresh['jti']

        self.client.post(self.request_url, {'email': self.user.email}, format='json')
        code = EmailVerificationCode.objects.get(
            user=self.user, purpose=EmailVerificationCode.PURPOSE_PASSWORD_RESET,
        )

        response = self.client.post(self.confirm_url, {
            'email': self.user.email,
            'code': code.code,
            'new_password': 'NewP4ssw0rd!',
        }, format='json')

        self.assertEqual(response.status_code, 200)
        stolen_token = OutstandingToken.objects.get(jti=stolen_jti)
        self.assertTrue(BlacklistedToken.objects.filter(token=stolen_token).exists())
