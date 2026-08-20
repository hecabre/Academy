from django.core.cache import cache
from rest_framework.test import APITestCase


class ThrottledAPITestCase(APITestCase):
    """Limpia el cache de throttling entre pruebas para evitar 429 por arrastre."""

    def setUp(self):
        super().setUp()
        cache.clear()
