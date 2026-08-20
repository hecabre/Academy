from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse

from users.models import EmailVerificationCode
from users.tests.base import ThrottledAPITestCase

User = get_user_model()


class UserLifecycleEndToEndTests(ThrottledAPITestCase):
    """Recorre el flujo completo: registro -> verificación -> login -> perfil,
    y por separado, login -> reset de password -> login con la nueva contraseña.
    Todas las llamadas salientes al microservicio de correo van mockeadas."""

    @patch('users.serializers.send_login_alert_email_task.delay')
    @patch('users.serializers.send_welcome_email_task.delay')
    @patch('users.serializers.send_verification_email')
    def test_registro_verificacion_login_y_perfil(self, mock_send_code, mock_welcome_delay, mock_login_delay):
        register_payload = {
            'email': 'e2e.user@example.com',
            'first_name': 'E2E',
            'last_name': 'User',
            'phone': '5555555555',
            'password': 'S3guraP4ssw0rd!',
        }

        register_response = self.client.post(reverse('register'), register_payload, format='json')
        self.assertEqual(register_response.status_code, 201)
        mock_send_code.assert_called_once()

        user = User.objects.get(email='e2e.user@example.com')
        self.assertFalse(user.is_verified)

        code = EmailVerificationCode.objects.get(user=user)

        login_before_verify = self.client.post(
            reverse('login'), {'email': user.email, 'password': register_payload['password']}, format='json',
        )
        self.assertEqual(login_before_verify.status_code, 400)

        verify_response = self.client.post(
            reverse('verify-email'), {'email': user.email, 'code': code.code}, format='json',
        )
        self.assertEqual(verify_response.status_code, 200)
        mock_welcome_delay.assert_called_once_with(user.id)

        user.refresh_from_db()
        self.assertTrue(user.is_verified)

        login_response = self.client.post(
            reverse('login'), {'email': user.email, 'password': register_payload['password']}, format='json',
        )
        self.assertEqual(login_response.status_code, 200)
        access_token = login_response.data['access']
        mock_login_delay.assert_called_once()

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        me_response = self.client.get(reverse('me'))
        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.data['email'], user.email)

    @patch('users.serializers.send_login_alert_email_task.delay')
    @patch('users.serializers.send_password_reset_email')
    def test_reset_password_y_login_con_nueva_password(self, mock_reset_send, mock_login_delay):
        old_password = 'OldP4ssw0rd!'
        new_password = 'NewP4ssw0rd!'
        user = User.objects.create_user(
            email='e2e.reset@example.com', first_name='E2E', last_name='Reset',
            phone='5555555555', password=old_password, is_verified=True,
        )

        self.client.post(reverse('password-reset'), {'email': user.email}, format='json')
        mock_reset_send.assert_called_once()
        code = EmailVerificationCode.objects.get(
            user=user, purpose=EmailVerificationCode.PURPOSE_PASSWORD_RESET,
        )

        confirm_response = self.client.post(reverse('password-reset-confirm'), {
            'email': user.email,
            'code': code.code,
            'new_password': new_password,
        }, format='json')
        self.assertEqual(confirm_response.status_code, 200)

        old_password_login = self.client.post(
            reverse('login'), {'email': user.email, 'password': old_password}, format='json',
        )
        self.assertEqual(old_password_login.status_code, 401)

        new_password_login = self.client.post(
            reverse('login'), {'email': user.email, 'password': new_password}, format='json',
        )
        self.assertEqual(new_password_login.status_code, 200)
        self.assertIn('access', new_password_login.data)
