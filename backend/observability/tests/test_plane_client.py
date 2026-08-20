from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings

from observability import plane_client


@override_settings(
    PLANE_BASE_URL='https://plane.dentarios.com.mx',
    PLANE_WORKSPACE_SLUG='dentarios',
    PLANE_PROJECT_ID='project-123',
    PLANE_API_KEY='secret-key',
)
class CreateIssueTests(TestCase):
    @patch('observability.plane_client.requests.post')
    def test_arma_la_url_y_headers_correctos(self, mock_post):
        mock_post.return_value = MagicMock(status_code=201, json=lambda: {'id': 'issue-1'})

        plane_client.create_issue('Título de prueba', priority='urgent')

        mock_post.assert_called_once()
        url = mock_post.call_args.args[0]
        self.assertEqual(
            url, 'https://plane.dentarios.com.mx/api/v1/workspaces/dentarios/projects/project-123/issues/',
        )
        headers = mock_post.call_args.kwargs['headers']
        self.assertEqual(headers['X-API-KEY'], 'secret-key')

    @patch('observability.plane_client.requests.post')
    def test_usa_el_state_id_por_defecto_si_no_se_pasa(self, mock_post):
        mock_post.return_value = MagicMock(status_code=201, json=lambda: {})

        plane_client.create_issue('Título', priority='high')

        payload = mock_post.call_args.kwargs['json']
        self.assertEqual(payload['state_id'], plane_client.DEFAULT_STATE_ID)
        self.assertEqual(payload['priority'], 'high')
        self.assertEqual(payload['name'], 'Título')
        self.assertNotIn('description_html', payload)

    @patch('observability.plane_client.requests.post')
    def test_incluye_descripcion_si_se_pasa(self, mock_post):
        mock_post.return_value = MagicMock(status_code=201, json=lambda: {})

        plane_client.create_issue('Título', description_html='<p>hola</p>')

        payload = mock_post.call_args.kwargs['json']
        self.assertEqual(payload['description_html'], '<p>hola</p>')

    @patch('observability.plane_client.requests.post')
    def test_relanza_si_plane_responde_error(self, mock_post):
        response = MagicMock(status_code=401)
        response.raise_for_status.side_effect = Exception('401 Unauthorized')
        mock_post.return_value = response

        with self.assertRaises(Exception):
            plane_client.create_issue('Título')
