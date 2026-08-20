import requests
from django.conf import settings


def _post(path, payload):
    """POST autenticado (header mailer-api-key) al microservicio mailer.
    Lanza si la respuesta no es 2xx (el llamador decide si capturarlo)."""
    url = settings.MAIL_SERVICE_URL.rstrip('/') + path
    headers = {'mailer-api-key': settings.MAILER_API_KEY}
    response = requests.post(url, json=payload, headers=headers, timeout=10)
    response.raise_for_status()


def send_welcome_email(email, name):
    _post('/mailer/welcome', {'email': email, 'name': name})


def send_verification_code(email, code):
    """`code` se envía como entero: el mailer arma el asunto/plantilla con un número."""
    _post('/mailer/code', {'email': email, 'code': int(code)})


def send_login_alert(email, name, when, ip_address, user_agent):
    _post('/mailer/login-alert', {
        'email': email,
        'name': name,
        'when': when,
        'ip': ip_address or 'desconocida',
        'userAgent': user_agent or 'desconocido',
    })


def send_live_session_reminder(email, name, course_name, local_date, local_time, timezone_label):
    """`local_date`/`local_time` ya vienen convertidos al huso del
    destinatario (ver `live_sessions.tasks`) — el mailer solo los muestra,
    no hace ninguna conversión de zona horaria."""
    _post('/mailer/live-session-reminder', {
        'email': email,
        'name': name,
        'courseName': course_name,
        'localDate': local_date,
        'localTime': local_time,
        'timezoneLabel': timezone_label,
    })


def send_sale_course_email(email, name, courses, total, payment_method):
    """`courses` es una lista de dicts {name, image, price} (todos str salvo
    `image`, que puede ser '' si el curso no tiene thumbnail pública)."""
    _post('/mailer/sale-course', {
        'customerName': name,
        'customerEmail': email,
        'courses': courses,
        'total': total,
        'paymentMethod': payment_method,
    })


def send_access_granted_email(email, name, course_name, modality):
    """Acceso otorgado sin pago (alta manual/cortesía, `AdminEnrollView`) —
    la compra pagada ya manda su propio correo (`send_sale_course_email`)."""
    _post('/mailer/access-granted', {
        'email': email, 'name': name, 'courseName': course_name, 'modality': modality,
    })


def send_course_updated_email(email, name, course_name, change_summary):
    _post('/mailer/course-updated', {
        'email': email, 'name': name, 'courseName': course_name, 'changeSummary': change_summary,
    })


def send_access_expiring_email(email, name, course_name, expires_at, days_left):
    _post('/mailer/access-expiring', {
        'email': email, 'name': name, 'courseName': course_name,
        'expiresAt': expires_at, 'daysLeft': days_left,
    })
