import hashlib
import hmac
import json
import time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from courses.models import MODALITY_LIVE, Course, Enrollment
from payments.models import Order

User = get_user_model()

WEBHOOK_SECRET = 'whsec_test_secret'


def stripe_signature_header(payload_bytes, secret=WEBHOOK_SECRET, timestamp=None):
    """Reproduce el algoritmo real de Stripe (HMAC-SHA256 sobre
    `{timestamp}.{payload}`) para probar la verificación de firma contra un
    payload firmado de verdad, no un mock de `construct_event`."""
    timestamp = timestamp or int(time.time())
    signed_payload = f'{timestamp}.{payload_bytes.decode()}'.encode()
    signature = hmac.new(secret.encode(), signed_payload, hashlib.sha256).hexdigest()
    return f't={timestamp},v1={signature}'


def make_checkout_completed_event(session_id, payment_intent='pi_test_123'):
    return json.dumps({
        'id': 'evt_test_123',
        'type': 'checkout.session.completed',
        'data': {'object': {'id': session_id, 'payment_intent': payment_intent}},
    }).encode()


@override_settings(STRIPE_WEBHOOK_SECRET=WEBHOOK_SECRET)
class StripeWebhookViewTests(APITestCase):
    def setUp(self):
        self.url = reverse('payments-webhook')
        self.user = User.objects.create_user(
            email='student@example.com', first_name='Est', last_name='Diante', phone='1',
            password='S3guraP4ssw0rd!', is_verified=True,
        )
        self.course = Course.objects.create(
            title='Google Ads', slug='google-ads', status=Course.STATUS_PUBLISHED, price=2000,
        )
        self.order = Order.objects.create(
            user=self.user, course=self.course, amount=2000, currency='mxn',
            stripe_checkout_session_id='cs_test_abc',
        )

    def _post(self, payload, signature):
        return self.client.post(
            self.url, data=payload, content_type='application/json', HTTP_STRIPE_SIGNATURE=signature,
        )

    def test_rechaza_firma_invalida(self):
        payload = make_checkout_completed_event('cs_test_abc')
        response = self._post(payload, 't=1,v1=firma-falsa')

        self.assertEqual(response.status_code, 400)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_PENDING)

    def test_rechaza_sin_header_de_firma(self):
        payload = make_checkout_completed_event('cs_test_abc')
        response = self.client.post(self.url, data=payload, content_type='application/json')

        self.assertEqual(response.status_code, 400)

    @patch('payments.emails.send_sale_course_email')
    def test_firma_valida_confirma_la_orden_e_inscribe(self, mock_send_email):
        payload = make_checkout_completed_event('cs_test_abc', payment_intent='pi_test_789')
        response = self._post(payload, stripe_signature_header(payload))

        self.assertEqual(response.status_code, 200)

        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_PAID)
        self.assertEqual(self.order.stripe_payment_intent_id, 'pi_test_789')
        self.assertIsNotNone(self.order.paid_at)

        enrollment = Enrollment.objects.get(user=self.user, course=self.course)
        self.assertTrue(enrollment.is_active())
        mock_send_email.assert_called_once()

    @patch('payments.emails.send_sale_course_email')
    def test_evento_reenviado_es_idempotente(self, mock_send_email):
        payload = make_checkout_completed_event('cs_test_abc')
        self._post(payload, stripe_signature_header(payload))
        self._post(payload, stripe_signature_header(payload))

        self.assertEqual(Enrollment.objects.filter(user=self.user, course=self.course).count(), 1)
        self.assertEqual(mock_send_email.call_count, 1)

    @patch('payments.views.notify_order_needs_review')
    @patch('payments.emails.send_sale_course_email')
    def test_segunda_compra_pagada_del_mismo_curso_queda_para_revision(self, mock_send_email, mock_notify):
        """Dos checkouts casi simultáneos del mismo alumno: si el segundo
        pago se confirma después de que el primero ya quedó pagado, no se
        vuelve a inscribir y la orden duplicada queda para revisión
        (reembolso manual) en vez de cobrar dos veces en silencio."""
        Order.objects.create(
            user=self.user, course=self.course, amount=2000, currency='mxn',
            status=Order.STATUS_PAID, stripe_checkout_session_id='cs_primera_pagada',
        )

        payload = make_checkout_completed_event('cs_test_abc')
        response = self._post(payload, stripe_signature_header(payload))

        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_NEEDS_REVIEW)
        self.assertFalse(Enrollment.objects.filter(user=self.user, course=self.course).exists())
        mock_send_email.assert_not_called()
        mock_notify.assert_called_once_with(self.order, reason='ya había una compra pagada de este curso')

    def test_evento_de_orden_desconocida_no_revienta(self):
        payload = make_checkout_completed_event('cs_test_no_existe')
        response = self._post(payload, stripe_signature_header(payload))

        self.assertEqual(response.status_code, 200)

    @patch('payments.views.notify_order_needs_review')
    @patch('payments.emails.send_sale_course_email')
    def test_pago_de_curso_borrado_entre_checkout_y_confirmacion_queda_para_revision(
        self, mock_send_email, mock_notify,
    ):
        """El curso se borró (borrado suave) después de que alguien ya había
        abierto el checkout — no se le puede dar acceso a algo que ya no
        existe en el catálogo, pero tampoco se pierde el registro del pago."""
        self.course.soft_delete()
        payload = make_checkout_completed_event('cs_test_abc')

        response = self._post(payload, stripe_signature_header(payload))

        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_NEEDS_REVIEW)
        self.assertFalse(Enrollment.objects.filter(user=self.user, course=self.course).exists())
        mock_send_email.assert_not_called()
        mock_notify.assert_called_once_with(self.order)

    @patch('payments.views.notify_order_needs_review')
    @patch('payments.emails.send_sale_course_email')
    def test_pago_confirmado_sin_cupo_queda_para_revision_y_no_inscribe(self, mock_send_email, mock_notify):
        """Dos compras casi simultáneas por el último cupo: la primera ya
        se procesó y ocupó el único lugar disponible antes de que este
        webhook llegue. No debe inscribir a nadie de más ni mandar el
        correo de venta — la orden queda marcada para que staff decida, y
        se crea una alerta en Plane para que alguien la vea."""
        live_course = Course.objects.create(
            title='Curso En Vivo', slug='curso-en-vivo', status=Course.STATUS_PUBLISHED,
            is_live=True, live_price=1800, live_capacity=1,
        )
        other_student = User.objects.create_user(
            email='otro@example.com', first_name='Otro', last_name='Alumno',
            phone='1', password='S3guraP4ssw0rd!', is_verified=True,
        )
        Enrollment.objects.create(
            user=other_student, course=live_course, modality=MODALITY_LIVE, status=Enrollment.STATUS_ACTIVE,
        )
        order = Order.objects.create(
            user=self.user, course=live_course, modality=MODALITY_LIVE, amount=1800, currency='mxn',
            stripe_checkout_session_id='cs_sold_out',
        )

        payload = make_checkout_completed_event('cs_sold_out')
        response = self._post(payload, stripe_signature_header(payload))

        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_NEEDS_REVIEW)
        self.assertFalse(Enrollment.objects.filter(user=self.user, course=live_course).exists())
        mock_send_email.assert_not_called()
        mock_notify.assert_called_once_with(order)

    @patch('payments.emails.notify_sale_email_failed')
    @patch('payments.emails.send_sale_course_email', side_effect=Exception('mailer caído'))
    def test_falla_de_correo_no_revienta_el_webhook_y_crea_alerta(self, mock_send_email, mock_notify):
        payload = make_checkout_completed_event('cs_test_abc')
        response = self._post(payload, stripe_signature_header(payload))

        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.STATUS_PAID)  # la compra sí se procesó
        mock_notify.assert_called_once()
        self.assertEqual(mock_notify.call_args.args[0], self.order)

    @patch('payments.emails.send_sale_course_email')
    def test_orden_de_invitado_se_confirma_e_inscribe_sin_usuario(self, mock_send_email):
        event_course = Course.objects.create(
            title='Taller de un día', slug='taller-un-dia', status=Course.STATUS_PUBLISHED,
            price=500, is_one_day_event=True,
        )
        order = Order.objects.create(
            user=None, guest_email='invitado@example.com', guest_name='Ana Invitada',
            course=event_course, amount=500, currency='mxn', stripe_checkout_session_id='cs_guest',
        )

        payload = make_checkout_completed_event('cs_guest')
        response = self._post(payload, stripe_signature_header(payload))

        self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_PAID)

        enrollment = Enrollment.objects.get(course=event_course, guest_email='invitado@example.com')
        self.assertIsNone(enrollment.user)
        self.assertEqual(enrollment.guest_name, 'Ana Invitada')
        self.assertTrue(enrollment.is_active())

        mock_send_email.assert_called_once()
        self.assertEqual(mock_send_email.call_args.kwargs['email'], 'invitado@example.com')
        self.assertEqual(mock_send_email.call_args.kwargs['name'], 'Ana Invitada')
