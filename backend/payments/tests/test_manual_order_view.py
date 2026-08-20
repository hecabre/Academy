from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from courses.models import MODALITY_PRESENTIAL, Course, Enrollment
from payments.models import Order

User = get_user_model()


class ManualOrderViewTests(APITestCase):
    """POST /api/payments/manual-orders/ — alta manual de compras pagadas
    por depósito/transferencia (seminarios presenciales, típicamente)."""

    def setUp(self):
        self.url = reverse('payments-manual-orders')
        self.staff = User.objects.create_superuser(
            email='staff@example.com', first_name='Staff', last_name='Uno',
            phone='1', password='S3guraP4ssw0rd!',
        )
        self.course = Course.objects.create(
            title='Seminario de Endodoncia', slug='seminario-endo', status=Course.STATUS_PUBLISHED,
            is_presential=True, presential_price=2500, presential_capacity=1,
        )

    def _payload(self, **overrides):
        payload = {
            'course_slug': self.course.slug, 'modality': MODALITY_PRESENTIAL,
            'email': 'deposito@example.com', 'name': 'Ana',
        }
        payload.update(overrides)
        return payload

    def test_requiere_ser_staff(self):
        response = self.client.post(self.url, self._payload())
        self.assertEqual(response.status_code, 401)

    @patch('payments.manual.send_order_confirmation_email')
    def test_staff_registra_una_orden_e_inscripcion(self, mock_send_email):
        self.client.force_authenticate(self.staff)
        response = self.client.post(self.url, self._payload(phone='5511223344'))

        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(guest_email='deposito@example.com')
        self.assertEqual(order.status, Order.STATUS_PAID)
        self.assertEqual(order.payment_method, Order.PAYMENT_METHOD_MANUAL)
        self.assertEqual(order.amount, self.course.presential_price)
        self.assertIsNone(order.user)
        self.assertEqual(order.guest_phone, '5511223344')
        self.assertTrue(Enrollment.objects.filter(course=self.course, guest_email='deposito@example.com').exists())
        mock_send_email.assert_called_once()

    @patch('payments.manual.send_order_confirmation_email')
    def test_no_liga_a_una_cuenta_existente_aunque_el_correo_coincida(self, mock_send_email):
        student = User.objects.create_user(
            email='deposito@example.com', first_name='Est', last_name='Diante',
            phone='1', password='S3guraP4ssw0rd!', is_verified=True,
        )
        self.client.force_authenticate(self.staff)

        response = self.client.post(self.url, self._payload())

        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.data['user'])
        self.assertFalse(Enrollment.objects.filter(user=student, course=self.course).exists())

    @patch('payments.manual.send_order_confirmation_email')
    def test_permite_forzar_un_monto(self, mock_send_email):
        self.client.force_authenticate(self.staff)
        response = self.client.post(self.url, self._payload(amount='1000'))

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['amount'], '1000.00')

    def test_modalidad_no_activa_es_rechazada(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(self.url, self._payload(modality='live'))

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Order.objects.filter(guest_email='deposito@example.com').exists())

    @patch('payments.manual.send_order_confirmation_email')
    def test_registra_aunque_ya_no_haya_cupo(self, mock_send_email):
        """Ya se depositó — el registro manual no depende del cupo del curso."""
        self.client.force_authenticate(self.staff)
        self.client.post(self.url, self._payload(email='primero@example.com'))

        response = self.client.post(self.url, self._payload(email='segundo@example.com'))

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Order.objects.filter(guest_email='segundo@example.com').exists())
        self.assertEqual(
            Enrollment.objects.filter(course=self.course, modality=MODALITY_PRESENTIAL).count(), 2,
        )
