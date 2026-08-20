from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from courses.models import Category, Course
from payments.models import Order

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


class SalesAnalyticsViewTests(APITestCase):
    def setUp(self):
        self.url = reverse('payments-analytics')
        self.admin = make_admin()
        self.course_a = Course.objects.create(
            title='Facebook Ads', slug='facebook-ads', status=Course.STATUS_PUBLISHED, price=1000,
        )
        self.course_b = Course.objects.create(
            title='Instagram Ads', slug='instagram-ads', status=Course.STATUS_PUBLISHED, price=1500,
        )

        self.category_facebook = Category.objects.create(name='Facebook Ads', slug='facebook-ads')
        self.category_marketing = Category.objects.create(name='Marketing', slug='marketing')
        self.course_a.categories.set([self.category_facebook, self.category_marketing])
        self.course_b.categories.set([self.category_marketing])

        for i in range(3):
            Order.objects.create(
                user=make_student(f'paid{i}@example.com'), course=self.course_a, amount=1000,
                status=Order.STATUS_PAID, stripe_checkout_session_id=f'cs_a_paid_{i}',
            )
        Order.objects.create(
            user=make_student('pending@example.com'), course=self.course_a, amount=1000,
            status=Order.STATUS_PENDING, stripe_checkout_session_id='cs_a_pending',
        )
        Order.objects.create(
            user=make_student('paid_b@example.com'), course=self.course_b, amount=1500,
            status=Order.STATUS_PAID, stripe_checkout_session_id='cs_b_paid',
        )

    def test_requiere_ser_staff(self):
        self.client.force_authenticate(make_student())
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_solo_cuenta_ordenes_pagadas(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        by_slug = {row['course_slug']: row for row in response.data['courses']}

        self.assertEqual(by_slug['facebook-ads']['purchases'], 3)
        self.assertEqual(float(by_slug['facebook-ads']['revenue']), 3000.0)
        self.assertEqual(by_slug['instagram-ads']['purchases'], 1)
        self.assertEqual(float(by_slug['instagram-ads']['revenue']), 1500.0)

        self.assertEqual(response.data['total_purchases'], 4)
        self.assertEqual(float(response.data['total_revenue']), 4500.0)

    def test_desglose_por_categoria_suma_en_todas_las_del_curso(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(self.url)

        by_slug = {row['category_slug']: row for row in response.data['categories']}

        # Marketing incluye ambos cursos: 3 (facebook-ads) + 1 (instagram-ads).
        self.assertEqual(by_slug['marketing']['purchases'], 4)
        self.assertEqual(float(by_slug['marketing']['revenue']), 4500.0)

        # Facebook Ads (categoría) solo incluye course_a.
        self.assertEqual(by_slug['facebook-ads']['purchases'], 3)
        self.assertEqual(float(by_slug['facebook-ads']['revenue']), 3000.0)

    def test_categorias_ordenadas_de_mas_a_menos_vendida(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get(self.url)

        slugs = [row['category_slug'] for row in response.data['categories']]

        self.assertEqual(slugs[0], 'marketing')
