from unittest.mock import patch

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory, TestCase

from courses.admin import CourseAdmin
from courses.models import Course, Enrollment

User = get_user_model()


class CourseAdminStripeSyncTests(TestCase):
    """`CourseAdmin.save_model` sincroniza el curso con Stripe cada vez que
    staff lo guarda desde /admin/ — ver payments.stripe_client.sync_course_to_stripe."""

    def setUp(self):
        self.site = AdminSite()
        self.admin = CourseAdmin(Course, self.site)
        self.request = RequestFactory().post('/admin/courses/course/add/')
        self.request.session = {}
        self.request._messages = FallbackStorage(self.request)

    @patch('payments.stripe_client.sync_course_to_stripe')
    def test_guardar_curso_con_precio_dispara_sync(self, mock_sync):
        course = Course(title='Curso', slug='curso', price=1000)
        self.admin.save_model(self.request, course, form=None, change=False)

        mock_sync.assert_called_once_with(course)
        self.assertTrue(Course.objects.filter(slug='curso').exists())

    @patch('payments.stripe_client.sync_course_to_stripe')
    def test_curso_gratis_no_dispara_sync(self, mock_sync):
        course = Course(title='Gratis', slug='gratis', price=0)
        self.admin.save_model(self.request, course, form=None, change=False)

        mock_sync.assert_not_called()

    @patch('payments.stripe_client.sync_course_to_stripe', side_effect=Exception('boom'))
    def test_falla_de_stripe_no_impide_guardar_el_curso(self, mock_sync):
        course = Course(title='Curso Falla', slug='curso-falla', price=1000)
        self.admin.save_model(self.request, course, form=None, change=False)

        mock_sync.assert_called_once()
        self.assertTrue(Course.objects.filter(slug='curso-falla').exists())


class CourseAdminDeletePermissionTests(TestCase):
    """El borrado real (a diferencia del borrado suave vía API) está
    bloqueado si el curso tiene inscripciones activas — evita que
    `on_delete=CASCADE` destruya Enrollment/Order sin forma de recuperarlas."""

    def setUp(self):
        self.site = AdminSite()
        self.admin = CourseAdmin(Course, self.site)
        self.request = RequestFactory().get('/admin/courses/course/')
        self.request.user = User.objects.create_superuser(
            email='admin@example.com', first_name='Admin', last_name='Istrador',
            phone='5555555555', password='pass',
        )
        self.course = Course.objects.create(title='Curso', slug='curso', price=100)

    def test_permite_borrar_curso_sin_inscripciones_activas(self):
        self.assertTrue(self.admin.has_delete_permission(self.request, self.course))

    def test_bloquea_borrar_curso_con_inscripciones_activas(self):
        student = User.objects.create_user(
            email='alumno@example.com', first_name='Est', last_name='Diante',
            phone='5555555555', password='pass', is_verified=True,
        )
        Enrollment.objects.create(user=student, course=self.course, status=Enrollment.STATUS_ACTIVE)

        self.assertFalse(self.admin.has_delete_permission(self.request, self.course))

    def test_permite_borrar_curso_con_inscripciones_revocadas(self):
        student = User.objects.create_user(
            email='alumno2@example.com', first_name='Est', last_name='Diante',
            phone='5555555555', password='pass', is_verified=True,
        )
        Enrollment.objects.create(user=student, course=self.course, status=Enrollment.STATUS_REVOKED)

        self.assertTrue(self.admin.has_delete_permission(self.request, self.course))

    def test_sin_objeto_no_bloquea_globalmente(self):
        """Sin `obj` (ej. la vista de listado decidiendo si mostrar la
        acción masiva) no hay nada que revisar por curso — se delega al
        chequeo estándar de permisos de Django."""
        self.assertTrue(self.admin.has_delete_permission(self.request, None))
