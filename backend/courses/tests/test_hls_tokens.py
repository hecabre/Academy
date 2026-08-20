from django.test import TestCase, override_settings

from courses import hls_tokens


@override_settings(HLS_TOKEN_EXPIRES_IN=3600)
class HlsTokenTests(TestCase):
    def test_token_valido_verifica_para_la_misma_leccion(self):
        token = hls_tokens.generate_token(42)

        self.assertTrue(hls_tokens.verify_token(token, 42))

    def test_token_no_sirve_para_otra_leccion(self):
        token = hls_tokens.generate_token(42)

        self.assertFalse(hls_tokens.verify_token(token, 99))

    def test_token_invalido_o_alterado_no_verifica(self):
        self.assertFalse(hls_tokens.verify_token('token-basura', 42))

    @override_settings(HLS_TOKEN_EXPIRES_IN=-1)
    def test_token_expirado_no_verifica(self):
        token = hls_tokens.generate_token(42)

        self.assertFalse(hls_tokens.verify_token(token, 42))
