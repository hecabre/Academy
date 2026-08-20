from datetime import datetime, timedelta, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from courses.models import MODALITY_LIVE, Course, Enrollment
from live_sessions.models import LiveSession
from live_sessions.tasks import send_live_session_reminder_emails_task, send_live_session_reminders

User = get_user_model()


@override_settings(LIVE_SESSION_REMINDER_LEAD_MINUTES=60)
class SendLiveSessionRemindersTests(TestCase):
    """Barrido periódico (Celery Beat): encuentra sesiones a punto de
    empezar y encola el recordatorio, sin volver a mandarlo en la
    siguiente pasada."""

    def setUp(self):
        self.course = Course.objects.create(
            title='Google Ads', slug='google-ads', status=Course.STATUS_PUBLISHED,
            is_live=True, live_price=100, live_capacity=10,
        )

    @patch('live_sessions.tasks.send_live_session_reminder_emails_task.delay')
    def test_encola_recordatorio_de_sesion_a_punto_de_empezar(self, mock_delay):
        session = LiveSession.objects.create(
            course=self.course, starts_at=timezone.now() + timedelta(minutes=30),
        )

        send_live_session_reminders()

        mock_delay.assert_called_once_with(session.id)
        session.refresh_from_db()
        self.assertIsNotNone(session.reminder_sent_at)

    @patch('live_sessions.tasks.send_live_session_reminder_emails_task.delay')
    def test_no_toca_sesiones_fuera_de_la_ventana(self, mock_delay):
        LiveSession.objects.create(course=self.course, starts_at=timezone.now() + timedelta(hours=5))
        LiveSession.objects.create(course=self.course, starts_at=timezone.now() - timedelta(minutes=5))

        send_live_session_reminders()

        mock_delay.assert_not_called()

    @patch('live_sessions.tasks.send_live_session_reminder_emails_task.delay')
    def test_no_reenvia_si_ya_se_mando(self, mock_delay):
        LiveSession.objects.create(
            course=self.course, starts_at=timezone.now() + timedelta(minutes=30),
            reminder_sent_at=timezone.now(),
        )

        send_live_session_reminders()

        mock_delay.assert_not_called()


class SendLiveSessionReminderEmailsTaskTests(TestCase):
    """Localiza fecha/hora al huso de cada inscrito (`User.timezone`) —
    mismo instante absoluto, distinta hora mostrada por país."""

    def setUp(self):
        self.course = Course.objects.create(
            title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED,
            is_live=True, live_price=100, live_capacity=10,
        )
        # 18:00 UTC == 12:00 en CDMX (UTC-6) == 13:00 en Bogotá (UTC-5).
        self.session = LiveSession.objects.create(
            course=self.course, starts_at=datetime(2026, 3, 5, 18, 0, tzinfo=dt_timezone.utc),
        )
        self.mx_user = User.objects.create_user(
            email='mx@example.com', first_name='Mex', last_name='Icana', phone='555',
            password='pass', is_verified=True, timezone='America/Mexico_City',
        )
        self.co_user = User.objects.create_user(
            email='co@example.com', first_name='Co', last_name='Lombiano', phone='555',
            password='pass', is_verified=True, timezone='America/Bogota',
        )
        for user in (self.mx_user, self.co_user):
            Enrollment.objects.create(user=user, course=self.course, modality=MODALITY_LIVE)

    @patch('live_sessions.tasks.send_live_session_reminder')
    def test_envia_a_cada_inscrito_con_su_hora_local(self, mock_send):
        send_live_session_reminder_emails_task(self.session.id)

        self.assertEqual(mock_send.call_count, 2)
        calls_by_email = {call.kwargs['email']: call.kwargs for call in mock_send.call_args_list}

        self.assertEqual(calls_by_email['mx@example.com']['local_time'], '12:00')
        self.assertEqual(calls_by_email['mx@example.com']['timezone_label'], 'America/Mexico_City')
        self.assertEqual(calls_by_email['co@example.com']['local_time'], '13:00')
        self.assertEqual(calls_by_email['co@example.com']['timezone_label'], 'America/Bogota')

    @patch('live_sessions.tasks.send_live_session_reminder')
    def test_no_manda_a_inscritos_de_otra_modalidad(self, mock_send):
        standard_user = User.objects.create_user(
            email='std@example.com', first_name='Std', last_name='User', phone='555',
            password='pass', is_verified=True,
        )
        Enrollment.objects.create(user=standard_user, course=self.course, modality='standard')

        send_live_session_reminder_emails_task(self.session.id)

        emails = {call.kwargs['email'] for call in mock_send.call_args_list}
        self.assertNotIn('std@example.com', emails)

    @patch('live_sessions.tasks.send_live_session_reminder')
    def test_un_correo_fallido_no_detiene_los_demas(self, mock_send):
        mock_send.side_effect = [Exception('mailer caído'), None]

        send_live_session_reminder_emails_task(self.session.id)

        self.assertEqual(mock_send.call_count, 2)

    @patch('live_sessions.tasks.send_live_session_reminder')
    def test_envia_tambien_a_invitados_sin_cuenta(self, mock_send):
        """Los eventos de un solo día (justo el tipo de curso con sesión en
        vivo) se pueden comprar sin cuenta — el recordatorio no puede
        depender de que exista un `User`."""
        Enrollment.objects.create(
            course=self.course, modality=MODALITY_LIVE,
            guest_email='invitado@example.com', guest_name='Invitado Sin Cuenta',
        )

        send_live_session_reminder_emails_task(self.session.id)

        self.assertEqual(mock_send.call_count, 3)
        calls_by_email = {call.kwargs['email']: call.kwargs for call in mock_send.call_args_list}
        guest_call = calls_by_email['invitado@example.com']
        self.assertEqual(guest_call['name'], 'Invitado Sin Cuenta')
        self.assertEqual(guest_call['timezone_label'], 'UTC')
