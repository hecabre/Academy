from unittest.mock import MagicMock, patch

from django.test import TestCase

from courses.models import Course
from payments import stripe_client


class SyncCourseToStripeTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(
            title='Google Ads', slug='google-ads', status=Course.STATUS_PUBLISHED, price=1500,
        )

    @patch('payments.stripe_client.stripe.Product.modify')
    @patch('payments.stripe_client.stripe.Price.create')
    @patch('payments.stripe_client.stripe.Product.create')
    def test_primera_sincronizacion_crea_product_y_price(self, mock_product_create, mock_price_create, mock_product_modify):
        mock_product_create.return_value = MagicMock(id='prod_123')
        mock_price_create.return_value = MagicMock(id='price_123')

        stripe_client.sync_course_to_stripe(self.course)

        mock_product_create.assert_called_once()
        self.assertEqual(mock_product_create.call_args.kwargs['name'], 'Google Ads')
        mock_price_create.assert_called_once()
        self.assertEqual(mock_price_create.call_args.kwargs['unit_amount'], 150000)
        self.assertEqual(mock_price_create.call_args.kwargs['currency'], 'mxn')
        mock_product_modify.assert_called_once_with('prod_123', default_price='price_123')

        self.course.refresh_from_db()
        self.assertEqual(self.course.stripe_product_id, 'prod_123')
        self.assertEqual(self.course.stripe_price_id, 'price_123')
        self.assertEqual(self.course.stripe_synced_price, self.course.price)

    @patch('payments.stripe_client.stripe.Price.modify')
    @patch('payments.stripe_client.stripe.Product.modify')
    @patch('payments.stripe_client.stripe.Price.create')
    @patch('payments.stripe_client.stripe.Product.create')
    def test_sin_cambios_no_vuelve_a_llamar_a_stripe(
        self, mock_product_create, mock_price_create, mock_product_modify, mock_price_modify,
    ):
        mock_product_create.return_value = MagicMock(id='prod_123')
        mock_price_create.return_value = MagicMock(id='price_123')
        stripe_client.sync_course_to_stripe(self.course)

        mock_product_create.reset_mock()
        mock_price_create.reset_mock()
        mock_product_modify.reset_mock()

        stripe_client.sync_course_to_stripe(self.course)

        mock_product_create.assert_not_called()
        mock_price_create.assert_not_called()
        # El nombre del Product sí se re-sincroniza siempre (es barato y
        # mantiene el título al día); lo que se evita es generar un Price
        # nuevo cuando el monto no cambió.
        mock_product_modify.assert_called_once_with('prod_123', name='Google Ads')
        mock_price_modify.assert_not_called()

    @patch('payments.stripe_client.stripe.Price.modify')
    @patch('payments.stripe_client.stripe.Product.modify')
    @patch('payments.stripe_client.stripe.Price.create')
    @patch('payments.stripe_client.stripe.Product.create')
    def test_cambio_de_precio_crea_price_nuevo_y_archiva_el_viejo(
        self, mock_product_create, mock_price_create, mock_product_modify, mock_price_modify,
    ):
        mock_product_create.return_value = MagicMock(id='prod_123')
        mock_price_create.return_value = MagicMock(id='price_123')
        stripe_client.sync_course_to_stripe(self.course)

        self.course.price = 2000
        self.course.save(update_fields=['price'])
        mock_product_modify.return_value = MagicMock(id='prod_123')
        mock_price_create.return_value = MagicMock(id='price_456')

        stripe_client.sync_course_to_stripe(self.course)

        # Reutiliza el mismo Product (solo lo actualiza), crea un Price nuevo.
        mock_product_create.assert_called_once()
        self.assertEqual(mock_price_create.call_count, 2)
        self.assertEqual(mock_price_create.call_args.kwargs['unit_amount'], 200000)
        mock_price_modify.assert_called_once_with('price_123', active=False)

        self.course.refresh_from_db()
        self.assertEqual(self.course.stripe_price_id, 'price_456')
        self.assertEqual(self.course.stripe_synced_price, 2000)


class CreateCheckoutSessionTests(TestCase):
    def setUp(self):
        self.user = self._make_user()
        self.course = Course.objects.create(
            title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED, price=1000,
        )

    def _make_user(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        return User.objects.create_user(
            email='student@example.com', first_name='Est', last_name='Diante', phone='1',
            password='S3guraP4ssw0rd!', is_verified=True,
        )

    @patch('payments.stripe_client.stripe.checkout.Session.create')
    @patch('payments.stripe_client.sync_course_to_stripe')
    def test_usa_el_price_id_sincronizado_en_vez_de_armar_el_monto(self, mock_sync, mock_session_create):
        def fake_sync(course):
            course.stripe_price_id = 'price_abc'
        mock_sync.side_effect = fake_sync
        mock_session_create.return_value = MagicMock(id='cs_test_1', url='https://checkout.stripe.com/pay/cs_test_1')

        stripe_client.create_checkout_session(self.course, self.user)

        mock_sync.assert_called_once_with(self.course)
        line_items = mock_session_create.call_args.kwargs['line_items']
        self.assertEqual(line_items, [{'price': 'price_abc', 'quantity': 1}])
        self.assertNotIn('price_data', line_items[0])


class ArchiveCourseInStripeTests(TestCase):
    """`archive_course_in_stripe` — llamado al hacer borrado suave (ver
    `CourseDetailView.delete`), desactiva Product y Price para que un
    checkout ya generado no le siga cobrando a nadie."""

    @patch('payments.stripe_client.stripe.Price.modify')
    @patch('payments.stripe_client.stripe.Product.modify')
    def test_desactiva_product_y_todos_los_price_sincronizados(self, mock_product_modify, mock_price_modify):
        course = Course.objects.create(
            title='Google Ads', slug='google-ads', status=Course.STATUS_PUBLISHED, price=1500,
            stripe_product_id='prod_123', stripe_price_id='price_standard',
            is_presential=True, presential_price=2000, presential_capacity=10,
            stripe_presential_price_id='price_presential',
            is_live=True, live_price=1800, live_capacity=10, stripe_live_price_id='price_live',
        )

        stripe_client.archive_course_in_stripe(course)

        mock_product_modify.assert_called_once_with('prod_123', active=False)
        called_price_ids = {call.args[0] for call in mock_price_modify.call_args_list}
        self.assertEqual(called_price_ids, {'price_standard', 'price_presential', 'price_live'})

    @patch('payments.stripe_client.stripe.Price.modify')
    @patch('payments.stripe_client.stripe.Product.modify')
    def test_no_llama_a_stripe_si_nunca_se_sincronizo(self, mock_product_modify, mock_price_modify):
        course = Course.objects.create(title='Curso sin Stripe', slug='sin-stripe', price=100)

        stripe_client.archive_course_in_stripe(course)

        mock_product_modify.assert_not_called()
        mock_price_modify.assert_not_called()
