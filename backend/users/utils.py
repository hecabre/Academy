from django.conf import settings

from . import mailer_client


def send_verification_email(user, code):
    """Envía el código de verificación de registro vía el microservicio mailer."""
    mailer_client.send_verification_code(user.email, code)


def send_welcome_email(user):
    """Envía el correo de bienvenida tras verificar la cuenta."""
    mailer_client.send_welcome_email(user.email, user.get_full_name() or user.first_name)


def get_client_ip(request):
    """IP real del cliente. Solo confía en X-Forwarded-For si hay un proxy
    de confianza configurado (`settings.TRUST_PROXY_HEADERS`) — de lo
    contrario el header lo controla el cliente y cualquiera puede
    falsificarlo para eludir el límite de dispositivos (ver
    users.access_control.register_device). Cuando sí se confía, se toma el
    último salto de la cadena, que es el que agrega nuestro propio proxy."""
    if settings.TRUST_PROXY_HEADERS:
        forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if forwarded_for:
            return forwarded_for.split(',')[-1].strip()
    return request.META.get('REMOTE_ADDR', '')


def send_login_alert_email(user, ip_address, user_agent, when):
    """Envía la alerta de seguridad de login (fecha, IP, dispositivo)."""
    mailer_client.send_login_alert(
        user.email,
        user.get_full_name() or user.first_name,
        when.strftime('%Y-%m-%d %H:%M:%S UTC'),
        ip_address,
        user_agent,
    )


def send_password_reset_email(user, code):
    """Envía el código de reset de contraseña. Reutiliza la plantilla de
    "código" del mailer (no hay una plantilla dedicada de reset)."""
    mailer_client.send_verification_code(user.email, code)
