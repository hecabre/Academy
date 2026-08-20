from unittest.mock import patch

from django.test import TestCase, override_settings

from observability.tasks import create_plane_issue_task


@override_settings(PLANE_API_KEY='secret-key')
class CreatePlaneIssueTaskTests(TestCase):
    @patch('observability.tasks.plane_client.create_issue')
    def test_llama_al_cliente_con_los_mismos_argumentos(self, mock_create_issue):
        create_plane_issue_task.run('Título', description_html='<p>x</p>', priority='urgent', state_id='st_1')

        mock_create_issue.assert_called_once_with(
            'Título', description_html='<p>x</p>', priority='urgent', state_id='st_1',
        )

    @patch('observability.tasks.plane_client.create_issue', side_effect=Exception('Plane caído'))
    def test_no_relanza_si_plane_falla(self, mock_create_issue):
        create_plane_issue_task.run('Título')  # no debe lanzar


@override_settings(PLANE_API_KEY='')
class CreatePlaneIssueTaskSinApiKeyTests(TestCase):
    @patch('observability.tasks.plane_client.create_issue')
    def test_no_llama_a_plane_si_no_hay_api_key(self, mock_create_issue):
        create_plane_issue_task.run('Título')

        mock_create_issue.assert_not_called()
