from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from courses.models import MODALITY_PRESENTIAL, MODALITY_STANDARD, Course, Enrollment
from payments.manual import register_manual_order
from payments.models import Order

User = get_user_model()


def make_student(email='ya-tiene-cuenta@example.com'):
    return User.objects.create_user(
        email=email, first_name='Est', last_name='Diante',
        phone='1', password='S3guraP4ssw0rd!', is_verified=True,
    )


class RegisterManualOrderTests(TestCase):
    """Alta manual de compras pagadas por depósito/transferencia — el caso
    típico son los seminarios presenciales que se cobran fuera de Stripe."""

    def setUp(self):
        self.course = Course.objects.create(
            title='Seminario de Ortodoncia', slug='seminario-orto', status=Course.STATUS_PUBLISHED,
            is_presential=True, presential_price=3000, presential_capacity=1,
        )

    @patch('payments.manual.send_order_confirmation_email')
    def test_registra_a_un_invitado_sin_cuenta(self, mock_send_email):
        order = register_manual_order(
            course=self.course, modality=MODALITY_PRESENTIAL,
            email='deposito@example.com', name='Dra. Ana', phone='5511223344',
        )

        self.assertEqual(order.status, Order.STATUS_PAID)
        self.assertEqual(order.payment_method, Order.PAYMENT_METHOD_MANUAL)
        self.assertIsNone(order.user)
        self.assertEqual(order.guest_email, 'deposito@example.com')
        self.assertEqual(order.guest_name, 'Dra. Ana')
        self.assertEqual(order.guest_phone, '5511223344')
        self.assertEqual(order.amount, self.course.presential_price)
        self.assertIsNotNone(order.paid_at)
        self.assertTrue(order.stripe_checkout_session_id.startswith('manual_'))

        enrollment = Enrollment.objects.get(course=self.course, guest_email='deposito@example.com')
        self.assertTrue(enrollment.is_active())
        self.assertEqual(enrollment.guest_phone, '5511223344')
        mock_send_email.assert_called_once_with(order)

    @patch('payments.manual.send_order_confirmation_email')
    def test_nunca_se_liga_a_una_cuenta_existente_aunque_el_correo_coincida(self, mock_send_email):
        student = make_student('ya-tiene-cuenta@example.com')

        order = register_manual_order(
            course=self.course, modality=MODALITY_PRESENTIAL,
            email='YA-TIENE-CUENTA@example.com', name='Dra. Ana',
        )

        self.assertIsNone(order.user)
        self.assertEqual(order.guest_email, 'ya-tiene-cuenta@example.com')
        self.assertFalse(Enrollment.objects.filter(user=student, course=self.course).exists())
        self.assertTrue(
            Enrollment.objects.filter(user=None, guest_email='ya-tiene-cuenta@example.com', course=self.course).exists(),
        )

    @patch('payments.manual.send_order_confirmation_email')
    def test_permite_forzar_un_monto_distinto_al_de_lista(self, mock_send_email):
        order = register_manual_order(
            course=self.course, modality=MODALITY_PRESENTIAL,
            email='descuento@example.com', name='Con Descuento', amount=1500,
        )

        self.assertEqual(order.amount, 1500)

    @patch('payments.manual.send_order_confirmation_email')
    def test_no_manda_correo_si_send_email_es_falso(self, mock_send_email):
        register_manual_order(
            course=self.course, modality=MODALITY_PRESENTIAL,
            email='sin-correo@example.com', name='Sin Correo', send_email=False,
        )

        mock_send_email.assert_not_called()

    @patch('payments.manual.send_order_confirmation_email')
    def test_registra_aunque_ya_no_haya_cupo(self, mock_send_email):
        """Ya se depositó — el alta manual no depende del cupo del curso
        (a diferencia del checkout normal, que sí lo respeta)."""
        register_manual_order(
            course=self.course, modality=MODALITY_PRESENTIAL, email='primero@example.com', name='Primero',
        )

        register_manual_order(
            course=self.course, modality=MODALITY_PRESENTIAL, email='segundo@example.com', name='Segundo',
        )

        self.assertEqual(Order.objects.filter(course=self.course, status=Order.STATUS_PAID).count(), 2)
        self.assertEqual(Enrollment.objects.filter(course=self.course).count(), 2)

    @patch('payments.manual.send_order_confirmation_email')
    def test_modalidad_standard_usa_el_precio_de_lista(self, mock_send_email):
        recorded = Course.objects.create(title='Curso Grabado', slug='curso-grabado', price=500)

        order = register_manual_order(
            course=recorded, modality=MODALITY_STANDARD, email='grabado@example.com', name='Sin Presencial',
        )

        self.assertEqual(order.amount, 500)
