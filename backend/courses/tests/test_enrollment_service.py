import threading

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, TransactionTestCase

from courses.enrollment_service import SoldOutError, enroll_user
from courses.models import MODALITY_LIVE, MODALITY_PRESENTIAL, MODALITY_STANDARD, Course, Enrollment

User = get_user_model()


def make_student(email):
    return User.objects.create_user(
        email=email, first_name='Est', last_name='Diante', phone='1',
        password='S3guraP4ssw0rd!', is_verified=True,
    )


class EnrollUserTests(TestCase):
    def setUp(self):
        self.course = Course.objects.create(
            title='Curso Presencial', slug='curso-presencial', status=Course.STATUS_PUBLISHED,
            is_presential=True, presential_price=1000, presential_capacity=1,
        )

    def test_inscribe_dentro_del_cupo(self):
        student = make_student('a@example.com')
        enrollment = enroll_user(student, self.course, modality=MODALITY_PRESENTIAL)

        self.assertEqual(enrollment.modality, MODALITY_PRESENTIAL)
        self.assertTrue(enrollment.is_active())

    def test_rechaza_si_no_hay_cupo(self):
        enroll_user(make_student('a@example.com'), self.course, modality=MODALITY_PRESENTIAL)

        with self.assertRaises(SoldOutError):
            enroll_user(make_student('b@example.com'), self.course, modality=MODALITY_PRESENTIAL)

    def test_modalidad_standard_no_tiene_limite(self):
        course = Course.objects.create(title='Curso Grabado', slug='curso-grabado', price=500)
        for i in range(5):
            enroll_user(make_student(f'std{i}@example.com'), course, modality=MODALITY_STANDARD)

        self.assertEqual(Enrollment.objects.filter(course=course).count(), 5)

    def test_reinscribir_al_mismo_usuario_no_cuenta_dos_veces_contra_su_propio_cupo(self):
        student = make_student('a@example.com')
        enroll_user(student, self.course, modality=MODALITY_PRESENTIAL)

        # Idempotente: el mismo usuario "vuelve a comprar" (p.ej. reintento
        # de webhook) sin que eso lo bloquee a él mismo por falta de cupo.
        enrollment = enroll_user(student, self.course, modality=MODALITY_PRESENTIAL)

        self.assertTrue(enrollment.is_active())
        self.assertEqual(Enrollment.objects.filter(course=self.course).count(), 1)

    def test_modalidades_distintas_tienen_cupos_independientes(self):
        course = Course.objects.create(
            title='Curso Mixto', slug='curso-mixto', status=Course.STATUS_PUBLISHED,
            is_presential=True, presential_price=1000, presential_capacity=1,
            is_live=True, live_price=800, live_capacity=1,
        )
        enroll_user(make_student('p@example.com'), course, modality=MODALITY_PRESENTIAL)
        enroll_user(make_student('l@example.com'), course, modality=MODALITY_LIVE)  # no debe lanzar

        with self.assertRaises(SoldOutError):
            enroll_user(make_student('p2@example.com'), course, modality=MODALITY_PRESENTIAL)
        with self.assertRaises(SoldOutError):
            enroll_user(make_student('l2@example.com'), course, modality=MODALITY_LIVE)


class EnrollGuestTests(TestCase):
    """Cursos de un solo día se pueden comprar sin cuenta — el invitado
    queda identificado por `guest_email` en vez de `user`."""

    def setUp(self):
        self.event = Course.objects.create(
            title='Taller de un día', slug='taller-un-dia', status=Course.STATUS_PUBLISHED,
            price=500, is_one_day_event=True, is_presential=True,
            presential_price=500, presential_capacity=1,
        )

    def test_inscribe_a_un_invitado_sin_usuario(self):
        enrollment = enroll_user(
            None, self.event, modality=MODALITY_PRESENTIAL,
            guest_email='invitado@example.com', guest_name='Ana',
        )

        self.assertIsNone(enrollment.user)
        self.assertEqual(enrollment.guest_email, 'invitado@example.com')
        self.assertTrue(enrollment.is_active())

    def test_requiere_usuario_o_guest_email(self):
        with self.assertRaises(ValueError):
            enroll_user(None, self.event, modality=MODALITY_PRESENTIAL)

    def test_invitado_cuenta_contra_el_cupo_igual_que_un_usuario(self):
        enroll_user(None, self.event, modality=MODALITY_PRESENTIAL, guest_email='primero@example.com')

        with self.assertRaises(SoldOutError):
            enroll_user(
                make_student('segundo@example.com'), self.event, modality=MODALITY_PRESENTIAL,
            )

    def test_reinscribir_al_mismo_invitado_no_cuenta_dos_veces(self):
        enroll_user(None, self.event, modality=MODALITY_PRESENTIAL, guest_email='invitado@example.com')
        enrollment = enroll_user(
            None, self.event, modality=MODALITY_PRESENTIAL, guest_email='invitado@example.com', guest_name='Ana',
        )

        self.assertTrue(enrollment.is_active())
        self.assertEqual(Enrollment.objects.filter(course=self.event).count(), 1)

    def test_bypass_capacity_ignora_el_cupo_lleno(self):
        """Usado por las altas manuales de seminarios (ya se pagó por fuera
        de la plataforma, así que el cupo no debe bloquear el registro)."""
        enroll_user(None, self.event, modality=MODALITY_PRESENTIAL, guest_email='primero@example.com')

        enrollment = enroll_user(
            make_student('segundo@example.com'), self.event, modality=MODALITY_PRESENTIAL, bypass_capacity=True,
        )

        self.assertTrue(enrollment.is_active())
        self.assertEqual(Enrollment.objects.filter(course=self.event, modality=MODALITY_PRESENTIAL).count(), 2)


class EnrollUserRaceConditionTests(TransactionTestCase):
    """Prueba real de concurrencia (dos hilos, dos conexiones de BD
    distintas) contra un curso con un solo cupo — reproduce el escenario
    que pidió arreglarse: dos personas comprando el último lugar casi al
    mismo tiempo. Requiere TransactionTestCase (no TestCase) porque
    `select_for_update` necesita transacciones reales, no el savepoint
    compartido que usa TestCase."""

    def test_dos_hilos_compitiendo_por_el_ultimo_cupo_solo_uno_gana(self):
        course = Course.objects.create(
            title='Curso Concurrencia', slug='curso-concurrencia', status=Course.STATUS_PUBLISHED,
            is_live=True, live_price=1000, live_capacity=1,
        )
        student_a = make_student('a@example.com')
        student_b = make_student('b@example.com')

        results = {}
        start_barrier = threading.Barrier(2)

        def attempt(name, student):
            start_barrier.wait()
            try:
                enroll_user(student, course, modality=MODALITY_LIVE)
                results[name] = 'ok'
            except SoldOutError:
                results[name] = 'sold_out'
            finally:
                connection.close()

        thread_a = threading.Thread(target=attempt, args=('a', student_a))
        thread_b = threading.Thread(target=attempt, args=('b', student_b))
        thread_a.start()
        thread_b.start()
        thread_a.join()
        thread_b.join()

        outcomes = sorted(results.values())
        self.assertEqual(outcomes, ['ok', 'sold_out'])
        self.assertEqual(
            Enrollment.objects.filter(course=course, modality=MODALITY_LIVE, status=Enrollment.STATUS_ACTIVE).count(),
            1,
        )
