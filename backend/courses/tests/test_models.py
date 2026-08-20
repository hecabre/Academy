from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from courses.models import Course, Enrollment

User = get_user_model()


class CoursePriceValidationTests(TestCase):
    """Los precios (price/presential_price/live_price) no pueden ser
    negativos — validado tanto a nivel de formulario/serializer
    (MinValueValidator, vía full_clean) como en la base de datos
    (CheckConstraint, red de seguridad ante un .save() que se salte
    full_clean, p.ej. desde un script o una migración de datos)."""

    def test_full_clean_rechaza_precio_negativo(self):
        course = Course(title='Curso', slug='curso', price=-100)
        with self.assertRaises(ValidationError):
            course.full_clean()

    def test_full_clean_rechaza_precio_presencial_negativo(self):
        course = Course(
            title='Curso', slug='curso', is_presential=True,
            presential_price=-1, presential_capacity=10,
        )
        with self.assertRaises(ValidationError):
            course.full_clean()

    def test_base_de_datos_rechaza_precio_negativo_aunque_se_salte_full_clean(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Course.objects.create(title='Curso', slug='curso', price=-1)

    def test_base_de_datos_rechaza_precio_en_vivo_negativo(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Course.objects.create(
                    title='Curso', slug='curso', is_live=True, live_price=-1, live_capacity=5,
                )

    def test_precio_cero_es_valido(self):
        course = Course(title='Curso Gratis', slug='curso-gratis', price=0)
        course.full_clean()  # no debe lanzar


class EnrollmentIsActiveTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='student@example.com', first_name='Est', last_name='Diante',
            phone='1', password='S3guraP4ssw0rd!', is_verified=True,
        )
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads')

    def test_activa_sin_fecha_de_expiracion(self):
        enrollment = Enrollment.objects.create(user=self.user, course=self.course)
        self.assertTrue(enrollment.is_active())

    def test_activa_con_fecha_de_expiracion_futura(self):
        enrollment = Enrollment.objects.create(
            user=self.user, course=self.course, expires_at=timezone.now() + timezone.timedelta(days=1),
        )
        self.assertTrue(enrollment.is_active())

    def test_inactiva_si_ya_expiro(self):
        enrollment = Enrollment.objects.create(
            user=self.user, course=self.course, expires_at=timezone.now() - timezone.timedelta(days=1),
        )
        self.assertFalse(enrollment.is_active())

    def test_inactiva_si_esta_revocada(self):
        enrollment = Enrollment.objects.create(user=self.user, course=self.course, status=Enrollment.STATUS_REVOKED)
        self.assertFalse(enrollment.is_active())


class CourseSlugUniqueWhenNotDeletedTests(TestCase):
    """El slug es único solo entre cursos NO borrados — borrar suavemente
    un curso debe liberar su slug para uno nuevo, ya que el registro
    borrado nunca desaparece de la tabla (ver `Course.soft_delete`)."""

    def test_no_permite_dos_cursos_activos_con_el_mismo_slug(self):
        Course.objects.create(title='Curso', slug='curso')

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Course.objects.create(title='Curso 2', slug='curso')

    def test_permite_reusar_el_slug_de_un_curso_borrado(self):
        original = Course.objects.create(title='Curso', slug='curso')
        original.soft_delete()

        nuevo = Course.objects.create(title='Curso Nuevo', slug='curso')

        self.assertIsNotNone(nuevo.pk)
        self.assertIsNone(nuevo.deleted_at)
