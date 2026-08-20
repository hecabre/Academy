from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from audit.models import AuditLog

User = get_user_model()


class AuditActorMiddlewareTests(APITestCase):
    """`AuditActorMiddleware` decodifica el JWT del request y lo deja
    disponible para el trigger de auditoría — sin esto, `changed_by_id`
    quedaría siempre nulo para cambios hechos vía API (JWT no usa sesión,
    así que `AuthenticationMiddleware` no resuelve el usuario real)."""

    def setUp(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_config('audit.user_id', '', false)")

    def test_cambio_via_api_queda_ligado_al_usuario_autenticado(self):
        user = User.objects.create_user(
            email='alumno@example.com', first_name='Est', last_name='Diante',
            phone='5555555555', password='S3guraP4ssw0rd!', is_verified=True,
        )
        token = RefreshToken.for_user(user).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        response = self.client.patch(reverse('me'), {'timezone': 'America/Bogota'}, format='json')

        self.assertEqual(response.status_code, 200)
        row = AuditLog.objects.filter(
            table_name='users_user', operation='UPDATE', row_id=str(user.id),
        ).latest('id')
        self.assertEqual(row.changed_by_id, user.id)

    @patch('users.serializers.send_verification_email')
    def test_sin_token_no_hay_actor(self, mock_send):
        response = self.client.post(reverse('register'), {
            'email': 'nuevo@example.com', 'first_name': 'Nuevo', 'last_name': 'Usuario',
            'phone': '5555555555', 'password': 'S3guraP4ssw0rd!',
        }, format='json')

        self.assertEqual(response.status_code, 201)
        user_id = User.objects.get(email='nuevo@example.com').id
        row = AuditLog.objects.get(table_name='users_user', operation='INSERT', row_id=str(user_id))
        self.assertIsNone(row.changed_by_id)

    def test_token_invalido_no_rompe_el_middleware(self):
        """Un token corrupto lo rechaza la autenticación normal de DRF (401)
        — lo que este test cubre es que decodificarlo dentro del middleware
        (antes de que DRF lo intente) no tumbe el request con un 500."""
        self.client.credentials(HTTP_AUTHORIZATION='Bearer token-invalido')

        response = self.client.get(reverse('course-list'))

        self.assertEqual(response.status_code, 401)
