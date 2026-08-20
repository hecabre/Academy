from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import serializers
from rest_framework.test import APIRequestFactory
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import Device
from users.serializers import EmailTokenObtainPairSerializer
from users.tests.base import ThrottledAPITestCase

User = get_user_model()


class LoginViewTests(ThrottledAPITestCase):
    def setUp(self):
        super().setUp()
        self.url = reverse('login')
        self.password = 'S3guraP4ssw0rd!'
        self.verified_user = User.objects.create_user(
            email='verified@example.com', first_name='Verified', last_name='User',
            phone='5555555555', password=self.password, is_verified=True,
        )
        self.unverified_user = User.objects.create_user(
            email='unverified@example.com', first_name='Unverified', last_name='User',
            phone='5555555555', password=self.password, is_verified=False,
        )

    @patch('users.serializers.send_login_alert_email_task.delay')
    def test_usuario_verificado_puede_iniciar_sesion_y_dispara_alerta(self, mock_delay):
        response = self.client.post(
            self.url, {'email': self.verified_user.email, 'password': self.password}, format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['email'], self.verified_user.email)
        mock_delay.assert_called_once()
        self.assertEqual(mock_delay.call_args[0][0], self.verified_user.id)

    @patch('users.serializers.send_login_alert_email_task.delay')
    def test_usuario_no_verificado_no_puede_iniciar_sesion(self, mock_delay):
        response = self.client.post(
            self.url, {'email': self.unverified_user.email, 'password': self.password}, format='json',
        )

        self.assertEqual(response.status_code, 400)
        mock_delay.assert_not_called()

    @patch('users.serializers.send_login_alert_email_task.delay')
    def test_password_incorrecta_es_rechazada(self, mock_delay):
        response = self.client.post(
            self.url, {'email': self.verified_user.email, 'password': 'incorrecta'}, format='json',
        )

        self.assertEqual(response.status_code, 401)
        mock_delay.assert_not_called()

    @patch('users.serializers.send_login_alert_email_task.delay')
    def test_usuario_bloqueado_no_puede_iniciar_sesion(self, mock_delay):
        self.verified_user.is_blocked = True
        self.verified_user.save(update_fields=['is_blocked'])

        response = self.client.post(
            self.url, {'email': self.verified_user.email, 'password': self.password}, format='json',
        )

        self.assertEqual(response.status_code, 400)
        mock_delay.assert_not_called()


class LoginDeviceLimitTests(ThrottledAPITestCase):
    """Regresión: un login que falla por el límite de dispositivos no debe
    revocar las sesiones que ya estaban activas (antes `enforce_single_session`
    corría antes que `register_device` y blacklisteaba todo aunque el login
    terminara rechazado)."""

    def test_login_fallido_por_limite_de_dispositivos_no_revoca_sesiones(self):
        user = User.objects.create_user(
            email='dispositivos@example.com', first_name='Disp', last_name='Os',
            phone='5555555555', password='S3guraP4ssw0rd!', is_verified=True,
        )
        factory = APIRequestFactory()

        third_jti = None
        for i in range(3):
            request = factory.post('/api/auth/login/', {}, format='json')
            request.META['HTTP_USER_AGENT'] = f'agente-{i}'
            request.META['REMOTE_ADDR'] = f'10.0.0.{i}'
            serializer = EmailTokenObtainPairSerializer(
                data={'email': user.email, 'password': 'S3guraP4ssw0rd!'},
                context={'request': request},
            )
            serializer.is_valid(raise_exception=True)
            if i == 2:
                third_jti = RefreshToken(serializer.validated_data['refresh'])['jti']

        self.assertEqual(Device.objects.filter(user=user).count(), 3)

        request4 = factory.post('/api/auth/login/', {}, format='json')
        request4.META['HTTP_USER_AGENT'] = 'agente-4'
        request4.META['REMOTE_ADDR'] = '10.0.0.9'
        serializer4 = EmailTokenObtainPairSerializer(
            data={'email': user.email, 'password': 'S3guraP4ssw0rd!'},
            context={'request': request4},
        )
        with self.assertRaises(serializers.ValidationError):
            serializer4.is_valid(raise_exception=True)

        # La sesión del 3er dispositivo (la única válida) sigue vigente.
        self.assertFalse(
            BlacklistedToken.objects.filter(token__jti=third_jti).exists(),
        )
        self.assertEqual(Device.objects.filter(user=user).count(), 3)
