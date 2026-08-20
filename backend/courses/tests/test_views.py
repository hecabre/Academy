from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from courses.models import Category, Course, Enrollment, Lesson, LessonProgress, Material, Module
from uploads.models import Upload

User = get_user_model()


def make_admin(email='admin@example.com'):
    return User.objects.create_superuser(
        email=email, first_name='Admin', last_name='Root', phone='1', password='S3guraP4ssw0rd!',
    )


def make_student(email='student@example.com'):
    return User.objects.create_user(
        email=email, first_name='Est', last_name='Diante', phone='1',
        password='S3guraP4ssw0rd!', is_verified=True,
    )


def make_video_upload(user, key='materials/uuid-video.mp4'):
    return Upload.objects.create(
        user=user, key=key, folder='materials', kind=Upload.KIND_VIDEO,
        content_type='video/mp4', declared_size=10, bucket='academy-r2-private',
        visibility=Upload.VISIBILITY_PRIVATE, status=Upload.STATUS_CONFIRMED,
    )


def make_document_upload(user, visibility=Upload.VISIBILITY_PUBLIC, bucket='academy-r2', key='materials/manual.pdf'):
    return Upload.objects.create(
        user=user, key=key, folder='materials', kind=Upload.KIND_DOCUMENT,
        content_type='application/pdf', declared_size=10, bucket=bucket,
        visibility=visibility, status=Upload.STATUS_CONFIRMED,
    )


class CourseListViewTests(APITestCase):
    def setUp(self):
        self.url = reverse('course-list')
        self.admin = make_admin()
        Course.objects.create(title='Publicado', slug='publicado', status=Course.STATUS_PUBLISHED)
        Course.objects.create(title='Borrador', slug='borrador', status=Course.STATUS_DRAFT)

    def test_anonimo_solo_ve_publicados(self):
        response = self.client.get(self.url)
        slugs = [c['slug'] for c in response.data['results']] if 'results' in response.data else \
            [c['slug'] for c in response.data]
        self.assertIn('publicado', slugs)
        self.assertNotIn('borrador', slugs)

    def test_admin_ve_tambien_borradores(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(self.url)
        slugs = [c['slug'] for c in response.data['results']] if 'results' in response.data else \
            [c['slug'] for c in response.data]
        self.assertIn('borrador', slugs)

    def test_curso_borrado_no_aparece_ni_para_staff(self):
        Course.objects.create(
            title='Borrado', slug='borrado', status=Course.STATUS_PUBLISHED, deleted_at=timezone.now(),
        )
        self.client.force_authenticate(self.admin)

        response = self.client.get(self.url)

        slugs = [c['slug'] for c in response.data['results']] if 'results' in response.data else \
            [c['slug'] for c in response.data]
        self.assertNotIn('borrado', slugs)


class CourseListFilterTests(APITestCase):
    def setUp(self):
        self.url = reverse('course-list')
        self.google = Category.objects.create(name='Google Ads', slug='google-ads')
        self.facebook = Category.objects.create(name='Facebook Ads', slug='facebook-ads')
        self.marketing = Category.objects.create(name='Marketing', slug='marketing')

        self.course_google = Course.objects.create(
            title='Curso Google Ads', slug='curso-google-ads', status=Course.STATUS_PUBLISHED,
            level=Course.LEVEL_BEGINNER,
        )
        self.course_google.categories.set([self.google, self.marketing])

        self.course_facebook = Course.objects.create(
            title='Curso Facebook Ads', slug='curso-facebook-ads', status=Course.STATUS_PUBLISHED,
            level=Course.LEVEL_EXPERT,
        )
        self.course_facebook.categories.set([self.facebook, self.marketing])

    def test_incluye_categorias_y_nivel_en_el_catalogo(self):
        response = self.client.get(self.url)
        by_slug = {c['slug']: c for c in response.data}

        self.assertEqual(by_slug['curso-google-ads']['level'], Course.LEVEL_BEGINNER)
        category_slugs = {c['slug'] for c in by_slug['curso-google-ads']['categories']}
        self.assertEqual(category_slugs, {'google-ads', 'marketing'})

    def test_filtra_por_categoria(self):
        response = self.client.get(self.url, {'category': 'facebook-ads'})
        slugs = [c['slug'] for c in response.data]

        self.assertEqual(slugs, ['curso-facebook-ads'])

    def test_filtra_por_categoria_compartida_devuelve_ambos_sin_duplicar(self):
        response = self.client.get(self.url, {'category': 'marketing'})
        slugs = sorted(c['slug'] for c in response.data)

        self.assertEqual(slugs, ['curso-facebook-ads', 'curso-google-ads'])

    def test_filtra_por_nivel(self):
        response = self.client.get(self.url, {'level': Course.LEVEL_EXPERT})
        slugs = [c['slug'] for c in response.data]

        self.assertEqual(slugs, ['curso-facebook-ads'])

    def test_nivel_invalido_responde_400(self):
        response = self.client.get(self.url, {'level': 'no-existe'})

        self.assertEqual(response.status_code, 400)
        self.assertIn('level', response.data)

    def test_categoria_con_formato_invalido_responde_400(self):
        response = self.client.get(self.url, {'category': 'no es un slug'})

        self.assertEqual(response.status_code, 400)
        self.assertIn('category', response.data)


class CourseListViewQueryCountTests(APITestCase):
    """El catálogo debe servirse con un número fijo de queries sin importar
    cuántos cursos existan (thumbnail vía select_related, categorías vía
    prefetch_related) — si alguien quita esos optimizadores, este test
    empieza a fallar al crecer los datos."""

    def setUp(self):
        self.url = reverse('course-list')
        self.admin = make_admin()
        marketing = Category.objects.create(name='Marketing', slug='marketing')
        for i in range(5):
            course = Course.objects.create(
                title=f'Curso {i}', slug=f'curso-{i}', status=Course.STATUS_PUBLISHED,
                thumbnail=make_document_upload(self.admin, key=f'thumbnails/curso-{i}.pdf'),
            )
            course.categories.add(marketing)

    def test_numero_de_queries_no_crece_con_la_cantidad_de_cursos(self):
        with self.assertNumQueries(2):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 5)


class CategoryListViewTests(APITestCase):
    def test_lista_todas_las_categorias(self):
        Category.objects.create(name='Google Ads', slug='google-ads')
        Category.objects.create(name='TikTok Ads', slug='tiktok-ads')

        response = self.client.get(reverse('category-list'))

        self.assertEqual(response.status_code, 200)
        names = {c['name'] for c in response.data}
        self.assertEqual(names, {'Google Ads', 'TikTok Ads'})


class CourseDetailViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.module = Module.objects.create(course=self.course, title='Módulo 1', order=1)
        self.video = make_video_upload(self.admin)
        self.lesson = Lesson.objects.create(module=self.module, title='Lección 1', order=1, video=self.video)
        self.url = reverse('course-detail', args=[self.course.slug])

    def test_muestra_estructura_y_no_esta_inscrito(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['is_enrolled'])
        self.assertEqual(len(response.data['modules']), 1)
        self.assertEqual(len(response.data['modules'][0]['lessons']), 1)
        self.assertTrue(response.data['modules'][0]['lessons'][0]['has_video'])

    def test_curso_en_borrador_da_404_a_anonimo(self):
        self.course.status = Course.STATUS_DRAFT
        self.course.save(update_fields=['status'])

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_estudiante_inscrito_ve_is_enrolled_true(self):
        student = make_student()
        Enrollment.objects.create(user=student, course=self.course)
        self.client.force_authenticate(student)

        response = self.client.get(self.url)

        self.assertTrue(response.data['is_enrolled'])


class CourseDetailViewQueryCountTests(APITestCase):
    """Verifica que el temario completo se sirva con un número fijo de
    queries (prefetch/select_related), sin importar cuántos módulos,
    lecciones o materiales tenga el curso — si alguien vuelve a introducir
    un N+1, este test empieza a fallar al crecer los datos."""

    def setUp(self):
        self.admin = make_admin()
        self.student = make_student()
        self.course = Course.objects.create(
            title='Curso Grande', slug='curso-grande', status=Course.STATUS_PUBLISHED,
        )
        self.course.materials.create(
            title='Guía general',
            file=make_document_upload(self.admin, key='materials/guia-general.pdf'),
            order=0,
        )

        for m in range(3):
            module = Module.objects.create(course=self.course, title=f'Módulo {m}', order=m)
            for l in range(3):
                lesson = Lesson.objects.create(
                    module=module, title=f'Lección {m}-{l}', order=l,
                    video=make_video_upload(self.admin, key=f'materials/video-{m}-{l}.mp4'),
                )
                Material.objects.create(
                    lesson=lesson, title=f'Material {m}-{l}',
                    file=make_document_upload(self.admin, key=f'materials/manual-{m}-{l}.pdf'), order=0,
                )
                LessonProgress.objects.create(
                    user=self.student, lesson=lesson, completed_at=timezone.now(),
                )

        self.url = reverse('course-detail', args=[self.course.slug])

    def test_numero_de_queries_no_crece_con_el_temario(self):
        self.client.force_authenticate(self.student)

        with self.assertNumQueries(8):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['modules']), 3)
        self.assertEqual(len(response.data['modules'][0]['lessons']), 3)
        # El prefetch filtrado a `user_progress` debe reflejar el progreso real.
        self.assertTrue(response.data['modules'][0]['lessons'][0]['completed'])

    def test_anonimo_tambien_tiene_queries_acotadas(self):
        with self.assertNumQueries(6):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['modules'][0]['lessons'][0]['completed'])


class LessonVideoViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.module = Module.objects.create(course=self.course, title='Módulo 1', order=1)
        self.video = make_video_upload(self.admin)
        self.lesson = Lesson.objects.create(module=self.module, title='Lección 1', order=1, video=self.video)
        self.url = reverse('lesson-video', args=[self.course.slug, self.lesson.id])

    def test_requiere_autenticacion(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 401)

    def test_usuario_no_inscrito_es_rechazado(self):
        self.client.force_authenticate(make_student())
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    @patch('courses.views.r2_client.generate_presigned_get')
    def test_usuario_inscrito_recibe_url_firmada(self, mock_presign):
        mock_presign.return_value = 'https://r2.example.com/signed-get-url'
        student = make_student()
        Enrollment.objects.create(user=student, course=self.course)
        self.client.force_authenticate(student)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['playback_url'], 'https://r2.example.com/signed-get-url')
        mock_presign.assert_called_once_with('academy-r2-private', 'materials/uuid-video.mp4', expires_in=600)
        self.assertNotIn('hls_master_url', response.data)

    @patch('courses.views.r2_client.generate_presigned_get')
    def test_incluye_hls_master_url_cuando_esta_listo(self, mock_presign):
        mock_presign.return_value = 'https://r2.example.com/signed-get-url'
        self.video.hls_status = Upload.HLS_STATUS_READY
        self.video.save(update_fields=['hls_status'])
        student = make_student()
        Enrollment.objects.create(user=student, course=self.course)
        self.client.force_authenticate(student)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIn(f'/lessons/{self.lesson.id}/hls/master.m3u8', response.data['hls_master_url'])

    @patch('courses.views.r2_client.generate_presigned_get')
    def test_admin_no_necesita_estar_inscrito(self, mock_presign):
        mock_presign.return_value = 'https://r2.example.com/signed-get-url'
        self.client.force_authenticate(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_expira_la_inscripcion_bloquea_el_video(self):
        student = make_student()
        Enrollment.objects.create(
            user=student, course=self.course, expires_at=timezone.now() - timezone.timedelta(days=1),
        )
        self.client.force_authenticate(student)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)


class LessonHLSViewTests(APITestCase):
    """GET /.../lessons/<id>/hls/<subpath> — manifest/segmentos HLS
    adaptativos, autenticado por JWT (master.m3u8) o por token de
    reproducción en la query string (todo lo demás)."""

    def setUp(self):
        self.admin = make_admin()
        self.student = make_student()
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.module = Module.objects.create(course=self.course, title='Módulo 1', order=1)
        self.video = make_video_upload(self.admin)
        self.video.hls_status = Upload.HLS_STATUS_READY
        self.video.save(update_fields=['hls_status'])
        self.lesson = Lesson.objects.create(module=self.module, title='Lección 1', order=1, video=self.video)
        Enrollment.objects.create(user=self.student, course=self.course)

        self.master_url = reverse('lesson-hls', args=[self.course.slug, self.lesson.id, 'master.m3u8'])

    def test_master_sin_autenticacion_es_rechazado(self):
        response = self.client.get(self.master_url)
        self.assertEqual(response.status_code, 401)

    def test_master_de_no_inscrito_es_rechazado(self):
        self.client.force_authenticate(make_student(email='otro@example.com'))
        response = self.client.get(self.master_url)
        self.assertEqual(response.status_code, 403)

    @patch('courses.views.r2_client.get_object_body')
    def test_master_reescribe_cada_linea_con_el_token(self, mock_get_body):
        mock_get_body.return_value = (
            b'#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=800000\n360p/playlist.m3u8\n'
        )
        self.client.force_authenticate(self.student)

        response = self.client.get(self.master_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/vnd.apple.mpegurl')
        mock_get_body.assert_called_once_with(self.video.bucket, f'hls/{self.video.id}/master.m3u8')
        body = response.content.decode('utf-8')
        self.assertIn('#EXTM3U', body)
        self.assertRegex(body, r'360p/playlist\.m3u8\?token=')

    @patch('courses.views.r2_client.get_object_body')
    def test_video_sin_hls_listo_responde_404(self, mock_get_body):
        self.video.hls_status = Upload.HLS_STATUS_PROCESSING
        self.video.save(update_fields=['hls_status'])
        self.client.force_authenticate(self.student)

        response = self.client.get(self.master_url)

        self.assertEqual(response.status_code, 404)
        mock_get_body.assert_not_called()

    @patch('courses.views.r2_client.get_object_body')
    def test_subpath_con_token_valido_no_necesita_jwt(self, mock_get_body):
        mock_get_body.return_value = b'#EXTM3U\nsegment_000.ts\n'
        from courses import hls_tokens
        token = hls_tokens.generate_token(self.lesson.id)
        url = reverse('lesson-hls', args=[self.course.slug, self.lesson.id, '360p/playlist.m3u8'])

        response = self.client.get(url, {'token': token})

        self.assertEqual(response.status_code, 200)
        mock_get_body.assert_called_once_with(self.video.bucket, f'hls/{self.video.id}/360p/playlist.m3u8')

    def test_subpath_con_token_invalido_es_rechazado(self):
        url = reverse('lesson-hls', args=[self.course.slug, self.lesson.id, '360p/playlist.m3u8'])

        response = self.client.get(url, {'token': 'token-basura'})

        self.assertEqual(response.status_code, 403)

    @patch('courses.views.r2_client.get_object_body')
    def test_segmento_ts_se_sirve_con_content_type_correcto(self, mock_get_body):
        mock_get_body.return_value = b'fake-segment-bytes'
        from courses import hls_tokens
        token = hls_tokens.generate_token(self.lesson.id)
        url = reverse('lesson-hls', args=[self.course.slug, self.lesson.id, '360p/segment_000.ts'])

        response = self.client.get(url, {'token': token})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'video/mp2t')
        self.assertEqual(response.content, b'fake-segment-bytes')

    def test_path_traversal_es_rechazado(self):
        self.client.force_authenticate(self.student)
        url = reverse('lesson-hls', args=[self.course.slug, self.lesson.id, '../../secret.txt'])

        response = self.client.get(url)

        self.assertEqual(response.status_code, 400)


class LessonCompleteAndProgressTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.module = Module.objects.create(course=self.course, title='Módulo 1', order=1)
        self.lesson1 = Lesson.objects.create(module=self.module, title='Lección 1', order=1)
        self.lesson2 = Lesson.objects.create(module=self.module, title='Lección 2', order=2)
        self.student = make_student()
        Enrollment.objects.create(user=self.student, course=self.course)
        self.client.force_authenticate(self.student)

    def test_marcar_leccion_completada(self):
        url = reverse('lesson-complete', args=[self.course.slug, self.lesson1.id])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            LessonProgress.objects.filter(user=self.student, lesson=self.lesson1, completed_at__isnull=False).exists(),
        )

    def test_progreso_refleja_lecciones_completadas(self):
        LessonProgress.objects.create(user=self.student, lesson=self.lesson1, completed_at='2026-01-01T00:00:00Z')

        response = self.client.get(reverse('course-progress', args=[self.course.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_lessons'], 2)
        self.assertEqual(response.data['completed_lessons'], 1)
        self.assertEqual(response.data['percent'], 50.0)

    def test_progreso_rechaza_a_no_inscritos(self):
        other = make_student(email='otro@example.com')
        self.client.force_authenticate(other)

        response = self.client.get(reverse('course-progress', args=[self.course.slug]))

        self.assertEqual(response.status_code, 403)


class AdminEnrollViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.student = make_student()
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.url = reverse('course-admin-enroll')

    def test_no_admin_es_rechazado(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(self.url, {'email': self.student.email, 'course_slug': self.course.slug})
        self.assertEqual(response.status_code, 403)

    @patch('courses.emails.send_access_granted_email')
    def test_admin_inscribe_a_un_usuario(self, mock_send):
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {'email': self.student.email, 'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 200)
        enrollment = Enrollment.objects.get(user=self.student, course=self.course)
        self.assertTrue(enrollment.is_active())
        mock_send.assert_called_once()
        self.assertEqual(mock_send.call_args.kwargs['email'], self.student.email)

    @patch('courses.emails.send_access_granted_email', side_effect=Exception('mailer caído'))
    def test_admin_inscribe_aunque_falle_el_correo(self, mock_send):
        """El fallo del correo de acceso habilitado no debe tumbar el alta manual."""
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {'email': self.student.email, 'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Enrollment.objects.filter(user=self.student, course=self.course).exists())

    def test_email_inexistente_falla(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {'email': 'nadie@example.com', 'course_slug': self.course.slug})

        self.assertEqual(response.status_code, 400)


class MaterialCreateViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)
        self.module = Module.objects.create(course=self.course, title='Módulo 1', order=1)
        self.lesson = Lesson.objects.create(module=self.module, title='Lección 1', order=1)
        self.document = make_document_upload(self.admin)
        self.url = reverse('material-create')

    def test_no_staff_es_rechazado(self):
        self.client.force_authenticate(make_student())
        response = self.client.post(self.url, {
            'upload_id': self.document.id, 'title': 'Manual', 'course_slug': self.course.slug,
        })
        self.assertEqual(response.status_code, 403)

    def test_staff_anexa_material_a_un_curso(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {
            'upload_id': self.document.id, 'title': 'Manual del curso', 'course_slug': self.course.slug,
        })

        self.assertEqual(response.status_code, 201)
        material = Material.objects.get(id=response.data['id'])
        self.assertEqual(material.course, self.course)
        self.assertIsNone(material.lesson)
        self.assertEqual(material.file, self.document)

    def test_staff_anexa_material_a_una_leccion(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {
            'upload_id': self.document.id, 'title': 'Guía de la lección', 'lesson_id': self.lesson.id,
        })

        self.assertEqual(response.status_code, 201)
        material = Material.objects.get(id=response.data['id'])
        self.assertEqual(material.lesson, self.lesson)
        self.assertIsNone(material.course)

    def test_rechaza_si_no_se_indica_curso_ni_leccion(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {'upload_id': self.document.id, 'title': 'Manual'})

        self.assertEqual(response.status_code, 400)

    def test_rechaza_si_se_indican_ambos(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {
            'upload_id': self.document.id, 'title': 'Manual',
            'course_slug': self.course.slug, 'lesson_id': self.lesson.id,
        })

        self.assertEqual(response.status_code, 400)

    def test_rechaza_upload_no_confirmado(self):
        pending = Upload.objects.create(
            user=self.admin, key='materials/pendiente.pdf', folder='materials', kind=Upload.KIND_DOCUMENT,
            content_type='application/pdf', declared_size=10, bucket='academy-r2',
            status=Upload.STATUS_VALIDATING,
        )
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.url, {
            'upload_id': pending.id, 'title': 'Manual', 'course_slug': self.course.slug,
        })

        self.assertEqual(response.status_code, 400)


class MaterialDownloadViewTests(APITestCase):
    def setUp(self):
        self.admin = make_admin()
        self.student = make_student()
        self.course = Course.objects.create(title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED)

    def test_requiere_autenticacion(self):
        document = make_document_upload(self.admin)
        material = Material.objects.create(course=self.course, title='Manual', file=document)

        response = self.client.get(reverse('material-download', args=[material.id]))

        self.assertEqual(response.status_code, 401)

    def test_no_inscrito_es_rechazado(self):
        document = make_document_upload(self.admin)
        material = Material.objects.create(course=self.course, title='Manual', file=document)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse('material-download', args=[material.id]))

        self.assertEqual(response.status_code, 403)

    def test_inscrito_recibe_url_publica_si_el_material_es_publico(self):
        document = make_document_upload(self.admin)  # público por defecto
        material = Material.objects.create(course=self.course, title='Manual', file=document)
        Enrollment.objects.create(user=self.student, course=self.course)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse('material-download', args=[material.id]))

        self.assertEqual(response.status_code, 200)
        self.assertIn('materials/manual.pdf', response.data['download_url'])

    @patch('courses.views.r2_client.generate_presigned_get')
    def test_inscrito_recibe_url_firmada_si_el_material_es_privado(self, mock_presign):
        mock_presign.return_value = 'https://r2.example.com/signed-get-url'
        document = make_document_upload(
            self.admin, visibility=Upload.VISIBILITY_PRIVATE, bucket='academy-r2-private',
            key='materials/privado.pdf',
        )
        material = Material.objects.create(course=self.course, title='Manual confidencial', file=document)
        Enrollment.objects.create(user=self.student, course=self.course)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse('material-download', args=[material.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['download_url'], 'https://r2.example.com/signed-get-url')
        mock_presign.assert_called_once_with('academy-r2-private', 'materials/privado.pdf', expires_in=600)

    def test_material_de_leccion_valida_por_el_curso_de_la_leccion(self):
        module = Module.objects.create(course=self.course, title='Módulo 1', order=1)
        lesson = Lesson.objects.create(module=module, title='Lección 1', order=1)
        document = make_document_upload(self.admin)
        material = Material.objects.create(lesson=lesson, title='Guía', file=document)
        Enrollment.objects.create(user=self.student, course=self.course)
        self.client.force_authenticate(self.student)

        response = self.client.get(reverse('material-download', args=[material.id]))

        self.assertEqual(response.status_code, 200)


class CourseSoftDeleteViewTests(APITestCase):
    """DELETE /api/courses/<slug>/ — borrado suave, solo staff. No borra la
    fila ni las inscripciones/órdenes; solo lo oculta y evita nuevas compras."""

    def setUp(self):
        self.admin = make_admin()
        self.student = make_student()
        self.course = Course.objects.create(title='Curso', slug='curso', status=Course.STATUS_PUBLISHED)
        self.url = reverse('course-detail', args=[self.course.slug])

    def test_staff_puede_borrar_suavemente(self):
        self.client.force_authenticate(self.admin)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 204)
        self.course.refresh_from_db()
        self.assertIsNotNone(self.course.deleted_at)

    def test_no_staff_es_rechazado(self):
        self.client.force_authenticate(self.student)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 403)
        self.course.refresh_from_db()
        self.assertIsNone(self.course.deleted_at)

    def test_anonimo_es_rechazado(self):
        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 401)

    def test_no_borra_la_fila_ni_las_inscripciones(self):
        Enrollment.objects.create(user=self.student, course=self.course, status=Enrollment.STATUS_ACTIVE)
        self.client.force_authenticate(self.admin)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 204)
        self.assertTrue(Course.objects.filter(pk=self.course.pk).exists())
        self.assertTrue(Enrollment.objects.filter(course=self.course, user=self.student).exists())

    def test_curso_ya_borrado_responde_404(self):
        self.course.deleted_at = timezone.now()
        self.course.save(update_fields=['deleted_at'])
        self.client.force_authenticate(self.admin)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 404)

    def test_curso_borrado_desaparece_del_detalle(self):
        self.course.deleted_at = timezone.now()
        self.course.save(update_fields=['deleted_at'])

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    @patch('payments.stripe_client.archive_course_in_stripe')
    def test_borrado_suave_archiva_el_curso_en_stripe(self, mock_archive):
        self.client.force_authenticate(self.admin)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 204)
        mock_archive.assert_called_once()
        self.assertEqual(mock_archive.call_args[0][0].pk, self.course.pk)

    @patch('payments.stripe_client.archive_course_in_stripe', side_effect=Exception('stripe caído'))
    def test_falla_de_stripe_no_impide_el_borrado_suave(self, mock_archive):
        self.client.force_authenticate(self.admin)

        response = self.client.delete(self.url)

        self.assertEqual(response.status_code, 204)
        self.course.refresh_from_db()
        self.assertIsNotNone(self.course.deleted_at)
