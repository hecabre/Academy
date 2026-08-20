from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from users.models import EmailVerificationCode

User = get_user_model()


class UserManagerTests(TestCase):
    def test_crear_usuario_normaliza_email_y_asigna_password(self):
        user = User.objects.create_user(
            email='Test@Example.com',
            first_name='Test',
            last_name='User',
            phone='5555555555',
            password='S3guraP4ssw0rd!',
        )

        self.assertEqual(user.email, 'test@example.com')
        self.assertTrue(user.check_password('S3guraP4ssw0rd!'))
        self.assertFalse(user.is_verified)
        self.assertFalse(user.is_staff)

    def test_crear_superusuario_asigna_flags(self):
        admin = User.objects.create_superuser(
            email='admin@example.com',
            first_name='Admin',
            last_name='Root',
            phone='5555555555',
            password='S3guraP4ssw0rd!',
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_verified)

    def test_crear_usuario_sin_email_lanza_error(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email='', password='x', first_name='A', last_name='B', phone='1')


class EmailVerificationCodeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='code@example.com',
            first_name='Code',
            last_name='Test',
            phone='5555555555',
            password='S3guraP4ssw0rd!',
        )

    def test_generar_codigo_tiene_seis_digitos_sin_ceros_a_la_izquierda(self):
        for _ in range(50):
            code = EmailVerificationCode.generate_code()
            self.assertEqual(len(code), 6)
            self.assertTrue(code.isdigit())
            self.assertGreaterEqual(int(code), 100000)

    def test_es_valido_para_codigo_reciente(self):
        verification = EmailVerificationCode.objects.create(user=self.user, code='123456')
        self.assertTrue(verification.is_valid())

    def test_es_invalido_cuando_ya_fue_usado(self):
        verification = EmailVerificationCode.objects.create(user=self.user, code='123456', is_used=True)
        self.assertFalse(verification.is_valid())

    def test_es_invalido_cuando_expiro(self):
        verification = EmailVerificationCode.objects.create(
            user=self.user, code='123456', expires_at=timezone.now() - timezone.timedelta(minutes=1),
        )
        self.assertFalse(verification.is_valid())
