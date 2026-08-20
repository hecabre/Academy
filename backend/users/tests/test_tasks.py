from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from users.tasks import send_login_alert_email_task, send_welcome_email_task

User = get_user_model()


class SendLoginAlertEmailTaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='login@example.com', first_name='Login', last_name='Alert',
            phone='5555555555', password='S3guraP4ssw0rd!',
        )

    @patch('users.tasks.send_login_alert_email')
    def test_envia_alerta_para_usuario_existente(self, mock_send):
        send_login_alert_email_task(self.user.id, '1.2.3.4', 'pytest-agent')

        self.assertEqual(mock_send.call_count, 1)
        args, _ = mock_send.call_args
        self.assertEqual(args[0], self.user)
        self.assertEqual(args[1], '1.2.3.4')
        self.assertEqual(args[2], 'pytest-agent')

    @patch('users.tasks.send_login_alert_email')
    def test_no_hace_nada_si_el_usuario_no_existe(self, mock_send):
        send_login_alert_email_task(999999, '1.2.3.4', 'pytest-agent')

        mock_send.assert_not_called()


class SendWelcomeEmailTaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='welcome@example.com', first_name='Welcome', last_name='User',
            phone='5555555555', password='S3guraP4ssw0rd!',
        )

    @patch('users.tasks.send_welcome_email')
    def test_envia_bienvenida_para_usuario_existente(self, mock_send):
        send_welcome_email_task(self.user.id)

        mock_send.assert_called_once_with(self.user)

    @patch('users.tasks.send_welcome_email')
    def test_no_hace_nada_si_el_usuario_no_existe(self, mock_send):
        send_welcome_email_task(999999)

        mock_send.assert_not_called()
