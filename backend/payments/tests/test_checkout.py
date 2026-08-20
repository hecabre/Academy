from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from courses.models import MODALITY_LIVE, MODALITY_PRESENTIAL, Course, Enrollment
from payments.models import Order

User = get_user_model()


def make_student(email='student@example.com'):
    return User.objects.create_user(
        email=email, first_name='Est', last_name='Diante', phone='1',
        password='S3guraP4ssw0rd!', is_verified=True,
    )


class CheckoutViewTests(APITestCase):
    def setUp(self):
        self.url = reverse('payments-checkout')
        self.student = make_student()
        self.course = Course.objects.create(
            title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED, price=1500,
        )

    def test_rechaza_anonimo_si_el_curso_no_es_de_un_dia(self):
        response = self.client.post(self.url, {'course_slug': self.course.slug})
        self.assertEqual(response.status_code, 400)

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_crea_order_pendiente_y_devuelve_url_de_stripe(self, mock_create_session):
        mock_create_session.return_value = MagicMock(
            id='cs_test_123', url='https://checkout.stripe.com/pay/cs_test_123',
        )
        self.client.force_authenticate(self.student)

        response = self.client.post(self.url, {'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['checkout_url'], 'https://checkout.stripe.com/pay/cs_test_123')

        order = Order.objects.get(stripe_checkout_session_id='cs_test_123')
        self.assertEqual(order.user, self.student)
        self.assertEqual(order.course, self.course)
        self.assertEqual(order.status, Order.STATUS_PENDING)
        self.assertEqual(order.amount, self.course.price)

    def test_rechaza_curso_inexistente_o_no_publicado(self):
        Course.objects.create(title='Borrador', slug='borrador', status=Course.STATUS_DRAFT, price=100)
        self.client.force_authenticate(self.student)

        response = self.client.post(self.url, {'course_slug': 'borrador'})

        self.assertEqual(response.status_code, 400)

    def test_rechaza_curso_borrado_aunque_siga_publicado(self):
        self.course.deleted_at = timezone.now()
        self.course.save(update_fields=['deleted_at'])
        self.client.force_authenticate(self.student)

        response = self.client.post(self.url, {'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 400)

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_rechaza_si_ya_esta_inscrito(self, mock_create_session):
        Enrollment.objects.create(user=self.student, course=self.course, status=Enrollment.STATUS_ACTIVE)
        self.client.force_authenticate(self.student)

        response = self.client.post(self.url, {'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 400)
        mock_create_session.assert_not_called()

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_rechaza_si_ya_hay_una_compra_pagada(self, mock_create_session):
        """Regresión: antes se podía pagar dos veces el mismo curso — el
        enroll es idempotente, pero el segundo cobro no se reembolsaba solo."""
        Order.objects.create(
            user=self.student, course=self.course, amount=1500, currency='mxn',
            status=Order.STATUS_PAID, stripe_checkout_session_id='cs_ya_pagada',
        )
        self.client.force_authenticate(self.student)

        response = self.client.post(self.url, {'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 400)
        mock_create_session.assert_not_called()

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_permite_volver_a_comprar_si_el_acceso_ya_vencio(self, mock_create_session):
        """Una inscripción expirada no bloquea la recompra: el acceso se
        reactiva con la nueva compra."""
        mock_create_session.return_value = MagicMock(
            id='cs_renovada', url='https://checkout.stripe.com/pay/cs_renovada',
        )
        Enrollment.objects.create(
            user=self.student, course=self.course, status=Enrollment.STATUS_ACTIVE,
            expires_at=timezone.now() - timezone.timedelta(days=1),
        )
        self.client.force_authenticate(self.student)

        response = self.client.post(self.url, {'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 201)


class CheckoutModalityTests(APITestCase):
    def setUp(self):
        self.url = reverse('payments-checkout')
        self.student = make_student()
        self.course = Course.objects.create(
            title='Curso Mixto', slug='curso-mixto', status=Course.STATUS_PUBLISHED, price=1500,
            is_presential=True, presential_price=3000, presential_capacity=1,
            is_live=True, live_price=2000, live_capacity=0,
        )
        self.client.force_authenticate(self.student)

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_checkout_presencial_usa_el_precio_de_esa_modalidad(self, mock_create_session):
        mock_create_session.return_value = MagicMock(id='cs_p', url='https://checkout.stripe.com/pay/cs_p')

        response = self.client.post(self.url, {'course_slug': self.course.slug, 'modality': MODALITY_PRESENTIAL})

        self.assertEqual(response.status_code, 201)
        mock_create_session.assert_called_once_with(
            course=self.course, user=self.student, guest_email='', modality=MODALITY_PRESENTIAL,
        )
        order = Order.objects.get(stripe_checkout_session_id='cs_p')
        self.assertEqual(order.modality, MODALITY_PRESENTIAL)
        self.assertEqual(order.amount, self.course.presential_price)

    def test_rechaza_modalidad_que_el_curso_no_ofrece(self):
        course = Course.objects.create(title='Solo Grabado', slug='solo-grabado', status=Course.STATUS_PUBLISHED, price=100)

        response = self.client.post(self.url, {'course_slug': course.slug, 'modality': MODALITY_PRESENTIAL})

        self.assertEqual(response.status_code, 400)

    def test_rechaza_checkout_si_ya_no_hay_cupo(self):
        # live_capacity=0 en el curso de setUp: ya está agotado de entrada.
        response = self.client.post(self.url, {'course_slug': self.course.slug, 'modality': MODALITY_LIVE})

        self.assertEqual(response.status_code, 400)


class CheckoutThrottleTests(APITestCase):
    """El límite configurado (DEFAULT_THROTTLE_RATES['checkout']) debe
    aplicarse de verdad: antes el scope era decorativo (faltaba
    throttle_classes) y cualquiera podía crear checkouts sin límite."""

    def setUp(self):
        cache.clear()
        self.url = reverse('payments-checkout')
        self.student = make_student()
        self.course = Course.objects.create(
            title='Curso', slug='curso', status=Course.STATUS_PUBLISHED, price=100,
        )
        self.client.force_authenticate(self.student)

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_respeta_el_limite_de_checkout(self, mock_create_session):
        mock_create_session.side_effect = [
            MagicMock(id=f'cs_throttle_{i}', url=f'https://checkout.stripe.com/pay/cs_throttle_{i}')
            for i in range(20)
        ]

        for _ in range(20):
            response = self.client.post(self.url, {'course_slug': self.course.slug})
            self.assertEqual(response.status_code, 201)

        response = self.client.post(self.url, {'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 429)


class GuestCheckoutTests(APITestCase):
    """Cursos de un solo día (Course.is_one_day_event) se pueden comprar
    sin sesión iniciada ni cuenta — ver payments.serializers.CheckoutSerializer."""

    def setUp(self):
        self.url = reverse('payments-checkout')
        self.event = Course.objects.create(
            title='Taller de un día', slug='taller-un-dia', status=Course.STATUS_PUBLISHED,
            price=500, is_one_day_event=True,
        )

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_anonimo_puede_comprar_un_curso_de_un_dia(self, mock_create_session):
        mock_create_session.return_value = MagicMock(id='cs_guest', url='https://checkout.stripe.com/pay/cs_guest')

        response = self.client.post(self.url, {
            'course_slug': self.event.slug, 'guest_email': 'invitado@example.com', 'guest_name': 'Juan Pérez',
        })

        self.assertEqual(response.status_code, 201)
        mock_create_session.assert_called_once_with(
            course=self.event, user=None, guest_email='invitado@example.com', modality='standard',
        )

        order = Order.objects.get(stripe_checkout_session_id='cs_guest')
        self.assertIsNone(order.user)
        self.assertEqual(order.guest_email, 'invitado@example.com')
        self.assertEqual(order.guest_name, 'Juan Pérez')

    def test_anonimo_sin_datos_de_invitado_es_rechazado(self):
        response = self.client.post(self.url, {'course_slug': self.event.slug})

        self.assertEqual(response.status_code, 400)

    def test_anonimo_con_correo_invalido_es_rechazado(self):
        response = self.client.post(self.url, {
            'course_slug': self.event.slug, 'guest_email': 'no-es-un-correo', 'guest_name': 'Juan',
        })

        self.assertEqual(response.status_code, 400)

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_usuario_logueado_tambien_puede_comprar_curso_de_un_dia_con_su_cuenta(self, mock_create_session):
        mock_create_session.return_value = MagicMock(id='cs_logged', url='https://checkout.stripe.com/pay/cs_logged')
        student = make_student('logueado@example.com')
        self.client.force_authenticate(student)

        response = self.client.post(self.url, {'course_slug': self.event.slug})

        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(stripe_checkout_session_id='cs_logged')
        self.assertEqual(order.user, student)
        self.assertEqual(order.guest_email, '')

    @patch('payments.views.stripe_client.create_checkout_session')
    def test_invitado_con_misma_compra_pagada_es_rechazado(self, mock_create_session):
        """El mismo correo de invitado no debe poder pagar dos veces el
        mismo curso de un solo día."""
        Order.objects.create(
            user=None, guest_email='invitado@example.com', course=self.event,
            amount=500, currency='mxn', status=Order.STATUS_PAID,
            stripe_checkout_session_id='cs_invitado_pagada',
        )

        response = self.client.post(self.url, {
            'course_slug': self.event.slug, 'guest_email': 'invitado@example.com', 'guest_name': 'Juan Pérez',
        })

        self.assertEqual(response.status_code, 400)
        mock_create_session.assert_not_called()
