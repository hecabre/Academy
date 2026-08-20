from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase

from audit.models import AuditLog
from courses.models import Course

User = get_user_model()


def _set_actor(user_id):
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('audit.user_id', %s, false)", [str(user_id or '')])


class CourseAuditTriggerTests(TestCase):
    """`audit_log_trigger` sobre `courses_course` (ver
    audit/migrations/0001_initial.py) — cursos creados/actualizados/borrados."""

    def setUp(self):
        _set_actor(None)

    def test_crear_actualizar_y_borrar_quedan_registrados(self):
        actor = User.objects.create_user(
            email='staff@example.com', first_name='S', last_name='T', phone='555',
            password='pass', is_staff=True,
        )
        _set_actor(actor.id)

        course = Course.objects.create(title='Curso', slug='curso', price=100)
        course.title = 'Curso actualizado'
        course.save()
        course_id = course.id
        course.delete()

        rows = list(AuditLog.objects.filter(table_name='courses_course', row_id=str(course_id)).order_by('id'))

        self.assertEqual([r.operation for r in rows], ['INSERT', 'UPDATE', 'DELETE'])
        self.assertTrue(all(r.changed_by_id == actor.id for r in rows))
        self.assertEqual(rows[1].new_data['title'], 'Curso actualizado')
        self.assertEqual(rows[1].old_data['title'], 'Curso')
        self.assertIsNone(rows[2].new_data)
        self.assertEqual(rows[2].old_data['title'], 'Curso actualizado')


class UserAuditTriggerTests(TestCase):
    """`audit_log_trigger` sobre `users_user` — nunca guarda el password
    (ni su hash), solo marca `metadata.password_changed` cuando cambia."""

    def setUp(self):
        _set_actor(None)

    def test_cambio_de_password_queda_marcado_sin_guardar_el_hash(self):
        user = User.objects.create_user(
            email='alumno@example.com', first_name='Est', last_name='Diante', phone='555', password='clave-vieja',
        )

        user.set_password('clave-nueva')
        user.save()

        row = AuditLog.objects.filter(table_name='users_user', row_id=str(user.id), operation='UPDATE').latest('id')
        self.assertEqual(row.metadata, {'password_changed': True})
        self.assertNotIn('password', row.new_data)
        self.assertNotIn('password', row.old_data)

    def test_actualizar_otro_campo_no_marca_password_changed(self):
        user = User.objects.create_user(
            email='alumno2@example.com', first_name='Est', last_name='Diante', phone='555', password='clave',
        )

        user.first_name = 'Nuevo'
        user.save()

        row = AuditLog.objects.filter(table_name='users_user', row_id=str(user.id), operation='UPDATE').latest('id')
        self.assertEqual(row.metadata, {})

    def test_sin_actor_configurado_changed_by_es_nulo(self):
        user = User.objects.create_user(
            email='sinactor@example.com', first_name='Sin', last_name='Actor', phone='555', password='clave',
        )

        row = AuditLog.objects.get(table_name='users_user', row_id=str(user.id), operation='INSERT')
        self.assertIsNone(row.changed_by_id)
