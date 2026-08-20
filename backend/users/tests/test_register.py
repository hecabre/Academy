from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse

from users.models import EmailVerificationCode
from users.tests.base import ThrottledAPITestCase

User = get_user_model()


class RegisterViewTests(ThrottledAPITestCase):
    def setUp(self):
        super().setUp()
        self.url = reverse('register')
        self.payload = {
            'email': 'new.user@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'phone': '5555555555',
            'password': 'S3guraP4ssw0rd!',
        }

    @patch('users.serializers.send_verification_email')
    def test_registro_crea_usuario_no_verificado_y_envia_codigo(self, mock_send):
        response = self.client.post(self.url, self.payload, format='json')

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(email='new.user@example.com')
        self.assertFalse(user.is_verified)
        self.assertTrue(user.check_password('S3guraP4ssw0rd!'))

        self.assertEqual(EmailVerificationCode.objects.filter(user=user).count(), 1)
        mock_send.assert_called_once()
        self.assertEqual(mock_send.call_args[0][0], user)

    @patch('users.serializers.send_verification_email')
    def test_registro_rechaza_email_duplicado(self, mock_send):
        User.objects.create_user(
            email='new.user@example.com', first_name='X', last_name='Y',
            phone='1', password='S3guraP4ssw0rd!',
        )

        response = self.client.post(self.url, self.payload, format='json')

        self.assertEqual(response.status_code, 400)
        mock_send.assert_not_called()

    @patch('users.serializers.send_verification_email')
    def test_registro_rechaza_password_debil(self, mock_send):
        self.payload['password'] = '123'

        response = self.client.post(self.url, self.payload, format='json')

        self.assertEqual(response.status_code, 400)
        mock_send.assert_not_called()

    @patch('users.serializers.send_verification_email')
    def test_registro_ignora_campos_sensibles_enviados_de_mas(self, mock_send):
        """Regresión del hallazgo de mass assignment latente en
        RegisterSerializer.create(): aunque el payload traiga is_staff,
        is_superuser, is_active, is_verified o is_blocked, el usuario debe
        quedar creado con los valores por default del modelo."""
        self.payload.update({
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
            'is_verified': True,
            'is_blocked': True,
        })

        response = self.client.post(self.url, self.payload, format='json')

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(email='new.user@example.com')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_verified)
        self.assertFalse(user.is_blocked)
