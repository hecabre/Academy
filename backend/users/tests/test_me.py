from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

User = get_user_model()


class MeViewTests(APITestCase):
    """GET/PATCH /api/auth/me/ — perfil y ajuste de huso horario (usado
    para localizar el recordatorio de sesión en vivo, ver `live_sessions`)."""

    def setUp(self):
        self.url = reverse('me')
        self.user = User.objects.create_user(
            email='alumno@example.com', first_name='Est', last_name='Diante',
            phone='5555555555', password='S3guraP4ssw0rd!', is_verified=True,
        )
        self.client.force_authenticate(self.user)

    def test_get_incluye_timezone_con_default(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['timezone'], 'America/Mexico_City')

    def test_patch_actualiza_el_huso_horario(self):
        response = self.client.patch(self.url, {'timezone': 'America/Bogota'}, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['timezone'], 'America/Bogota')
        self.user.refresh_from_db()
        self.assertEqual(self.user.timezone, 'America/Bogota')

    def test_patch_rechaza_un_huso_horario_invalido(self):
        response = self.client.patch(self.url, {'timezone': 'No/Existe'}, format='json')

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.timezone, 'America/Mexico_City')

    def test_requiere_autenticacion(self):
        self.client.force_authenticate(None)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)
