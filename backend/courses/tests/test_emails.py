from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from courses.emails import (
    send_access_expiring_notification,
    send_access_granted_notification,
    send_course_content_updated_notification,
)
from courses.models import Course, Enrollment

User = get_user_model()


class CourseEmailsTests(TestCase):
    """Resuelven el destinatario (usuario con cuenta o invitado) y nunca
    revientan al llamador si el mailer falla — mismo criterio que
    `live_sessions.tasks` y `payments.emails`."""

    def setUp(self):
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.user = User.objects.create_user(
            email='user@example.com', first_name='Ana', last_name='López', phone='555', password='pass',
        )

    @patch('courses.emails.send_access_granted_email')
    def test_acceso_habilitado_usa_datos_del_usuario(self, mock_send):
        enrollment = Enrollment.objects.create(user=self.user, course=self.course, modality='standard')

        send_access_granted_notification(enrollment)

        mock_send.assert_called_once_with(
            email='user@example.com', name='Ana López', course_name='Facebook Ads', modality='standard',
        )

    @patch('courses.emails.send_access_granted_email')
    def test_acceso_habilitado_usa_datos_del_invitado(self, mock_send):
        enrollment = Enrollment.objects.create(
            course=self.course, modality='standard', guest_email='invitado@example.com', guest_name='Invitado',
        )

        send_access_granted_notification(enrollment)

        self.assertEqual(mock_send.call_args.kwargs['email'], 'invitado@example.com')
        self.assertEqual(mock_send.call_args.kwargs['name'], 'Invitado')

    @patch('courses.emails.send_access_granted_email', side_effect=Exception('mailer caído'))
    def test_acceso_habilitado_no_revienta_si_falla_el_mailer(self, mock_send):
        enrollment = Enrollment.objects.create(user=self.user, course=self.course, modality='standard')

        send_access_granted_notification(enrollment)  # no debe lanzar

    @patch('courses.emails.send_course_updated_email')
    def test_actualizacion_de_curso(self, mock_send):
        enrollment = Enrollment.objects.create(user=self.user, course=self.course, modality='standard')

        send_course_content_updated_notification(enrollment, 'Se agregó una nueva lección: "Intro".')

        mock_send.assert_called_once_with(
            email='user@example.com', name='Ana López', course_name='Facebook Ads',
            change_summary='Se agregó una nueva lección: "Intro".',
        )

    @patch('courses.emails.send_access_expiring_email')
    def test_vencimiento_de_acceso(self, mock_send):
        expires_at = timezone.now() + timezone.timedelta(days=7)
        enrollment = Enrollment.objects.create(
            user=self.user, course=self.course, modality='standard', expires_at=expires_at,
        )

        send_access_expiring_notification(enrollment, 7)

        mock_send.assert_called_once_with(
            email='user@example.com', name='Ana López', course_name='Facebook Ads',
            expires_at=expires_at.strftime('%d/%m/%Y'), days_left=7,
        )
