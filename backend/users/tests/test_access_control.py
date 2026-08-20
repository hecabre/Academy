from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from users.models import Device
from users.tests.base import ThrottledAPITestCase

User = get_user_model()


@patch('users.serializers.send_login_alert_email_task.delay')
class DeviceLimitTests(ThrottledAPITestCase):
    """Límite de 3 dispositivos activos por cuenta (`MAX_DEVICES_PER_USER`),
    revisado en cada login."""

    def setUp(self):
        super().setUp()
        self.url = reverse('login')
        self.password = 'S3guraP4ssw0rd!'
        self.user = User.objects.create_user(
            email='alumno@example.com', first_name='Est', last_name='Diante',
            phone='5555555555', password=self.password, is_verified=True,
        )

    def _login(self, user_agent):
        return self.client.post(
            self.url, {'email': self.user.email, 'password': self.password}, format='json',
            HTTP_USER_AGENT=user_agent,
        )

    def test_registra_un_dispositivo_nuevo_por_login(self, mock_delay):
        response = self._login('DeviceA')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Device.objects.filter(user=self.user).count(), 1)

    def test_el_mismo_dispositivo_no_cuenta_dos_veces(self, mock_delay):
        self._login('DeviceA')
        self._login('DeviceA')

        self.assertEqual(Device.objects.filter(user=self.user).count(), 1)

    def test_permite_hasta_tres_dispositivos(self, mock_delay):
        for device in ('DeviceA', 'DeviceB', 'DeviceC'):
            response = self._login(device)
            self.assertEqual(response.status_code, 200)

        self.assertEqual(Device.objects.filter(user=self.user).count(), 3)

    def test_rechaza_un_cuarto_dispositivo(self, mock_delay):
        for device in ('DeviceA', 'DeviceB', 'DeviceC'):
            self._login(device)

        response = self._login('DeviceD')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Device.objects.filter(user=self.user).count(), 3)
        self.assertFalse(Device.objects.filter(user=self.user, user_agent='DeviceD').exists())

    def test_reingresar_desde_un_dispositivo_ya_registrado_no_cuenta_como_nuevo(self, mock_delay):
        for device in ('DeviceA', 'DeviceB', 'DeviceC'):
            self._login(device)

        response = self._login('DeviceA')  # ya tiene 3, pero este ya estaba registrado

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Device.objects.filter(user=self.user).count(), 3)


@patch('users.serializers.send_login_alert_email_task.delay')
class SingleActiveSessionTests(ThrottledAPITestCase):
    """Solo puede haber un refresh token activo a la vez por usuario — un
    login nuevo blacklistea la sesión anterior."""

    def setUp(self):
        super().setUp()
        self.url = reverse('login')
        self.refresh_url = reverse('token_refresh')
        self.password = 'S3guraP4ssw0rd!'
        self.user = User.objects.create_user(
            email='alumno@example.com', first_name='Est', last_name='Diante',
            phone='5555555555', password=self.password, is_verified=True,
        )

    def _login(self, user_agent='DeviceA'):
        return self.client.post(
            self.url, {'email': self.user.email, 'password': self.password}, format='json',
            HTTP_USER_AGENT=user_agent,
        )

    def test_login_nuevo_invalida_el_refresh_token_anterior(self, mock_delay):
        first_login = self._login('DeviceA')
        old_refresh = first_login.data['refresh']

        second_login = self._login('DeviceB')
        new_refresh = second_login.data['refresh']

        self.assertNotEqual(old_refresh, new_refresh)

        old_jti = OutstandingToken.objects.get(token=old_refresh).jti
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=old_jti).exists())

        response = self.client.post(self.refresh_url, {'refresh': old_refresh}, format='json')
        self.assertEqual(response.status_code, 401)

    def test_login_nuevo_no_invalida_su_propio_refresh_token(self, mock_delay):
        login = self._login('DeviceA')
        refresh = login.data['refresh']

        jti = OutstandingToken.objects.get(token=refresh).jti
        self.assertFalse(BlacklistedToken.objects.filter(token__jti=jti).exists())

        response = self.client.post(self.refresh_url, {'refresh': refresh}, format='json')
        self.assertEqual(response.status_code, 200)
