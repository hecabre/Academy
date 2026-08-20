from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from courses.models import Course, Enrollment
from courses.tasks import (
    send_access_expiring_notification_task,
    send_access_expiring_reminders,
    send_course_updated_notifications_task,
)

User = get_user_model()


class SendCourseUpdatedNotificationsTaskTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.user = User.objects.create_user(
            email='user@example.com', first_name='Ana', last_name='López', phone='555', password='pass',
        )

    @patch('courses.tasks.send_course_content_updated_notification')
    def test_avisa_a_cada_inscrito_activo(self, mock_notify):
        Enrollment.objects.create(user=self.user, course=self.course, modality='standard')

        send_course_updated_notifications_task(self.course.id, 'Se agregó una nueva lección.')

        mock_notify.assert_called_once()
        self.assertEqual(mock_notify.call_args.args[1], 'Se agregó una nueva lección.')

    @patch('courses.tasks.send_course_content_updated_notification')
    def test_no_avisa_a_inscripcion_revocada(self, mock_notify):
        Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard', status=Enrollment.STATUS_REVOKED,
        )

        send_course_updated_notifications_task(self.course.id, 'cambio')

        mock_notify.assert_not_called()


class SendAccessExpiringRemindersTests(TestCase):
    """Barrido periódico: avisa 7 y 1 día antes de vencer, sin reenviar en
    la siguiente pasada."""

    def setUp(self):
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.user = User.objects.create_user(
            email='user@example.com', first_name='Ana', last_name='López', phone='555', password='pass',
        )

    @patch('courses.tasks.send_access_expiring_notification_task.delay')
    def test_encola_aviso_de_7_dias(self, mock_delay):
        enrollment = Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard',
            expires_at=timezone.now() + timedelta(days=6),
        )

        send_access_expiring_reminders()

        mock_delay.assert_any_call(enrollment.id, 7)
        enrollment.refresh_from_db()
        self.assertIsNotNone(enrollment.expiry_notice_7d_sent_at)

    @patch('courses.tasks.send_access_expiring_notification_task.delay')
    def test_encola_aviso_de_1_dia(self, mock_delay):
        enrollment = Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard',
            expires_at=timezone.now() + timedelta(hours=12),
        )

        send_access_expiring_reminders()

        mock_delay.assert_any_call(enrollment.id, 1)
        enrollment.refresh_from_db()
        self.assertIsNotNone(enrollment.expiry_notice_1d_sent_at)

    @patch('courses.tasks.send_access_expiring_notification_task.delay')
    def test_no_toca_inscripciones_sin_vencimiento(self, mock_delay):
        Enrollment.objects.create(user=self.user, course=self.course, modality='standard', expires_at=None)

        send_access_expiring_reminders()

        mock_delay.assert_not_called()

    @patch('courses.tasks.send_access_expiring_notification_task.delay')
    def test_no_toca_inscripciones_fuera_de_la_ventana(self, mock_delay):
        Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard',
            expires_at=timezone.now() + timedelta(days=30),
        )

        send_access_expiring_reminders()

        mock_delay.assert_not_called()

    @patch('courses.tasks.send_access_expiring_notification_task.delay')
    def test_no_reenvia_si_ya_se_mando_el_aviso_de_7_dias(self, mock_delay):
        Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard',
            expires_at=timezone.now() + timedelta(days=6),
            expiry_notice_7d_sent_at=timezone.now(),
        )

        send_access_expiring_reminders()

        mock_delay.assert_not_called()

    @patch('courses.tasks.send_access_expiring_notification_task.delay')
    def test_no_avisa_acceso_ya_vencido(self, mock_delay):
        Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard',
            expires_at=timezone.now() - timedelta(hours=1),
        )

        send_access_expiring_reminders()

        mock_delay.assert_not_called()


class SendAccessExpiringNotificationTaskTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.user = User.objects.create_user(
            email='user@example.com', first_name='Ana', last_name='López', phone='555', password='pass',
        )

    @patch('courses.tasks.send_access_expiring_notification')
    def test_manda_el_aviso(self, mock_notify):
        enrollment = Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard',
            expires_at=timezone.now() + timedelta(days=7),
        )

        send_access_expiring_notification_task(enrollment.id, 7)

        mock_notify.assert_called_once_with(enrollment, 7)

    @patch('courses.tasks.send_access_expiring_notification')
    def test_inscripcion_borrada_no_falla(self, mock_notify):
        send_access_expiring_notification_task(999999, 7)

        mock_notify.assert_not_called()
