from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from courses.models import Course, Lesson, Material, Module
from uploads.models import Upload

User = get_user_model()


def make_video_upload(user):
    return Upload.objects.create(
        user=user, key='courses/video.mp4', folder='courses', kind=Upload.KIND_VIDEO,
        content_type='video/mp4', declared_size=10, bucket='academy-r2-private',
        status=Upload.STATUS_CONFIRMED,
    )


class CourseContentUpdatedSignalsTests(TestCase):
    """Solo cambios de contenido disparan el aviso (video reemplazado,
    lección/material nuevo) — no cambios menores como el título o el orden."""

    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@example.com', first_name='A', last_name='B', phone='1', password='pass', is_staff=True,
        )
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.module = Module.objects.create(course=self.course, title='Módulo 1', order=1)

    @patch('courses.signals.send_course_updated_notifications_task.delay')
    def test_nueva_leccion_dispara_el_aviso(self, mock_delay):
        lesson = Lesson.objects.create(module=self.module, title='Intro', order=1)

        mock_delay.assert_called_once()
        args = mock_delay.call_args.args
        self.assertEqual(args[0], self.course.id)
        self.assertIn(lesson.title, args[1])

    @patch('courses.signals.send_course_updated_notifications_task.delay')
    def test_reemplazar_el_video_dispara_el_aviso(self, mock_delay):
        lesson = Lesson.objects.create(module=self.module, title='Intro', order=1)
        mock_delay.reset_mock()

        lesson.video = make_video_upload(self.admin)
        lesson.save()

        mock_delay.assert_called_once()
        args = mock_delay.call_args.args
        self.assertEqual(args[0], self.course.id)
        self.assertIn('video', args[1])

    @patch('courses.signals.send_course_updated_notifications_task.delay')
    def test_cambiar_solo_el_titulo_no_dispara_el_aviso(self, mock_delay):
        lesson = Lesson.objects.create(module=self.module, title='Intro', order=1)
        mock_delay.reset_mock()

        lesson.title = 'Introducción'
        lesson.save()

        mock_delay.assert_not_called()

    @patch('courses.signals.send_course_updated_notifications_task.delay')
    def test_nuevo_material_de_curso_dispara_el_aviso(self, mock_delay):
        material = Material.objects.create(
            course=self.course, title='Guía PDF', file=make_video_upload(self.admin),
        )

        mock_delay.assert_called_once()
        args = mock_delay.call_args.args
        self.assertEqual(args[0], self.course.id)
        self.assertIn(material.title, args[1])

    @patch('courses.signals.send_course_updated_notifications_task.delay')
    def test_nuevo_material_de_leccion_dispara_el_aviso(self, mock_delay):
        lesson = Lesson.objects.create(module=self.module, title='Intro', order=1)
        mock_delay.reset_mock()

        Material.objects.create(lesson=lesson, title='Guía de la lección', file=make_video_upload(self.admin))

        mock_delay.assert_called_once()
        self.assertEqual(mock_delay.call_args.args[0], self.course.id)

    @patch('courses.signals.send_course_updated_notifications_task.delay')
    def test_editar_material_existente_no_dispara_el_aviso(self, mock_delay):
        material = Material.objects.create(
            course=self.course, title='Guía PDF', file=make_video_upload(self.admin),
        )
        mock_delay.reset_mock()

        material.order = 2
        material.save()

        mock_delay.assert_not_called()
