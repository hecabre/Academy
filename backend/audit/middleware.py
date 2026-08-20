from django.db import connection
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

_jwt_auth = JWTAuthentication()


class AuditActorMiddleware:
    """Deja el id del usuario autenticado disponible para los triggers de
    Postgres (`audit_log_trigger`, ver `audit/migrations/0001_initial.py`)
    vía `set_config('audit.user_id', ...)`, así un INSERT/UPDATE/DELETE
    sobre `users_user`/`courses_course` queda ligado a quién lo hizo.

    Django's `AuthenticationMiddleware` no sirve para esto: con JWT (sin
    sesión) el `request.user` que ve un middleware normal siempre es
    anónimo — DRF resuelve el usuario real más tarde, dentro de la vista.
    Por eso este middleware decodifica el JWT por su cuenta (barato, con
    `try/except` que nunca bloquea el request) solo para tener el id a
    tiempo; la autenticación real de la vista corre exactamente igual
    después, sin depender de esto."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user_id = self._resolve_user_id(request)
        if user_id is None:
            # Sin usuario que registrar no se toca la base: el tráfico
            # anónimo (catálogo público, el de más volumen) no paga ninguna
            # query extra. Es seguro porque todo request que sí escribe la
            # variable la limpia en su `finally`, así que una conexión
            # reutilizada nunca llega acá con un actor viejo pegado.
            return self.get_response(request)

        self._set_actor(user_id)
        try:
            return self.get_response(request)
        finally:
            self._set_actor(None)

    def _resolve_user_id(self, request):
        try:
            header = _jwt_auth.get_header(request)
            if header is None:
                return None
            raw_token = _jwt_auth.get_raw_token(header)
            if raw_token is None:
                return None
            validated_token = _jwt_auth.get_validated_token(raw_token)
            return validated_token.get('user_id')
        except (InvalidToken, TokenError):
            return None

    def _set_actor(self, user_id):
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_config('audit.user_id', %s, false)", [str(user_id or '')])
