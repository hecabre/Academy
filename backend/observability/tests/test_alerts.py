from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from courses.models import MODALITY_LIVE, Course
from observability.alerts import notify_order_needs_review, notify_sale_email_failed
from payments.models import Order

User = get_user_model()


class NotifyOrderNeedsReviewTests(TestCase):
    @patch('observability.alerts.create_plane_issue_task.delay')
    def test_arma_titulo_y_prioridad_urgente(self, mock_delay):
        user = User.objects.create_user(
            email='student@example.com', first_name='Est', last_name='Diante',
            phone='1', password='S3guraP4ssw0rd!', is_verified=True,
        )
        course = Course.objects.create(
            title='Curso En Vivo', slug='curso-en-vivo', status=Course.STATUS_PUBLISHED,
            is_live=True, live_price=1800, live_capacity=1,
        )
        order = Order.objects.create(
            user=user, course=course, modality=MODALITY_LIVE, amount=1800, currency='mxn',
            stripe_checkout_session_id='cs_1', stripe_payment_intent_id='pi_1',
        )

        notify_order_needs_review(order)

        mock_delay.assert_called_once()
        kwargs = mock_delay.call_args.kwargs
        self.assertIn(str(order.id), kwargs['title'])
        self.assertEqual(kwargs['priority'], 'urgent')
        self.assertIn(user.email, kwargs['description_html'])
        self.assertIn(course.title, kwargs['description_html'])


class NotifySaleEmailFailedTests(TestCase):
    @patch('observability.alerts.create_plane_issue_task.delay')
    def test_arma_titulo_y_prioridad_media(self, mock_delay):
        user = User.objects.create_user(
            email='student2@example.com', first_name='Est', last_name='Diante',
            phone='1', password='S3guraP4ssw0rd!', is_verified=True,
        )
        course = Course.objects.create(title='Google Ads', slug='google-ads', price=1000)
        order = Order.objects.create(
            user=user, course=course, amount=1000, currency='mxn', stripe_checkout_session_id='cs_2',
        )

        notify_sale_email_failed(order, ValueError('mailer caído'))

        mock_delay.assert_called_once()
        kwargs = mock_delay.call_args.kwargs
        self.assertIn(str(order.id), kwargs['title'])
        self.assertEqual(kwargs['priority'], 'medium')
        self.assertIn('mailer caído', kwargs['description_html'])
