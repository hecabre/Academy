from django.conf import settings
from django.core import signing

# Los reproductores HLS (sobre todo Safari, que usa HLS nativo sin soporte
# de headers custom) resuelven el manifest y cada segmento como peticiones
# GET normales a URLs relativas — nunca reenvían el header Authorization
# original. Por eso la autorización real (JWT + estar inscrito, ver
# `courses.views.LessonHLSView`) se hace UNA vez, al pedir `master.m3u8`, y
# de ahí en más cada línea del manifest lleva este token firmado en la
# query string en su lugar.
_SALT = 'courses.hls_playback'


def generate_token(lesson_id):
    return signing.dumps(lesson_id, salt=_SALT)


def verify_token(token, lesson_id):
    try:
        value = signing.loads(token, salt=_SALT, max_age=settings.HLS_TOKEN_EXPIRES_IN)
    except signing.BadSignature:
        return False
    return value == lesson_id
