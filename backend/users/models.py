import random
from zoneinfo import available_timezones

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def validate_timezone(value):
    """Valida contra la base IANA (`zoneinfo`) — mismo formato que usa
    `live_sessions` para localizar el recordatorio de sesión en vivo de
    cada usuario (ej. 'America/Bogota', 'America/Mexico_City')."""
    if value not in available_timezones():
        raise ValidationError(f'"{value}" no es una zona horaria IANA válida.')


class UserManager(BaseUserManager):
    """Manager de `User` que usa email en vez de username como identificador."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        """Normaliza el email, crea el usuario y guarda el password hasheado."""
        if not email:
            raise ValueError('El email es obligatorio')
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Crea un usuario regular (sin permisos de staff/superusuario)."""
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Crea un superusuario: staff, superuser y verificado desde el inicio."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_verified', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('El superusuario debe tener is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('El superusuario debe tener is_superuser=True')

        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Usuario de la plataforma. El email es el identificador de login
    (no hay username); requiere nombre, apellido y teléfono al registrarse."""

    email = models.EmailField('correo electrónico', unique=True)
    first_name = models.CharField('nombre', max_length=150)
    last_name = models.CharField('apellido', max_length=150)
    phone = models.CharField('teléfono', max_length=20)

    is_verified = models.BooleanField('verificado', default=False)
    is_active = models.BooleanField('activo', default=True)
    is_staff = models.BooleanField('staff', default=False)
    # Bloqueo manual desde /admin/ (cuenta problemática, fraude, etc.) — a
    # diferencia de `is_active` (lo usa Django internamente para permisos),
    # este es el que revisa el login (`users.access_control`) y devuelve un
    # mensaje explícito en vez de un error genérico de credenciales.
    is_blocked = models.BooleanField('acceso bloqueado', default=False)
    date_joined = models.DateTimeField('fecha de registro', default=timezone.now)
    # Zona horaria IANA del usuario (ej. 'America/Bogota') — usada para
    # localizar el recordatorio de sesión en vivo (ver `live_sessions`):
    # todos reciben el aviso en el mismo instante absoluto, pero cada quien
    # lo ve en su propia hora local. Default: sede de la empresa (CDMX).
    timezone = models.CharField(
        'zona horaria', max_length=64, default='America/Mexico_City', validators=[validate_timezone],
    )

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name', 'phone']

    class Meta:
        verbose_name = 'usuario'
        verbose_name_plural = 'usuarios'

    def __str__(self):
        return self.email

    def get_full_name(self):
        """Nombre y apellido concatenados; usado en correos y en la UI."""
        return f'{self.first_name} {self.last_name}'.strip()

    def get_short_name(self):
        return self.first_name


def default_code_expiry():
    """Los códigos de verificación/reset expiran 15 minutos después de creados."""
    return timezone.now() + timezone.timedelta(minutes=15)


class EmailVerificationCode(models.Model):
    """Código de 6 dígitos de un solo uso, enviado por correo. Se reutiliza
    tanto para verificar la cuenta al registrarse como para resetear la
    contraseña (`purpose` distingue el caso)."""

    PURPOSE_EMAIL_VERIFICATION = 'email_verification'
    PURPOSE_PASSWORD_RESET = 'password_reset'
    PURPOSE_CHOICES = (
        (PURPOSE_EMAIL_VERIFICATION, 'Verificación de correo'),
        (PURPOSE_PASSWORD_RESET, 'Restablecimiento de contraseña'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='verification_codes',
    )
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES, default=PURPOSE_EMAIL_VERIFICATION)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=default_code_expiry)
    is_used = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'código de verificación'
        verbose_name_plural = 'códigos de verificación'

    def __str__(self):
        return f'{self.user.email} - {self.code}'

    def is_valid(self):
        """True si el código no se ha usado y todavía no expira."""
        return not self.is_used and timezone.now() <= self.expires_at

    @staticmethod
    def generate_code():
        """Genera un código de 6 dígitos sin ceros a la izquierda (el mailer
        lo envía como número, no como string, así que un cero inicial se
        perdería en el correo)."""
        return str(random.randint(100000, 999999))


class Device(models.Model):
    """Dispositivo desde el que un usuario inició sesión — fingerprint simple
    (hash de user-agent + IP), sin dependencias externas. Sirve para limitar
    cuántos dispositivos puede tener una cuenta activos a la vez
    (`settings.MAX_DEVICES_PER_USER`); no es una sesión (esa la maneja JWT),
    es solo el registro de "ya vimos este dispositivo entrar"."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='devices')
    fingerprint = models.CharField(max_length=64)  # sha256(ip + user-agent)
    user_agent = models.CharField(max_length=255, blank=True, default='')
    ip_address = models.CharField(max_length=45, blank=True, default='')
    first_login = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'fingerprint')
        ordering = ['first_login']
        verbose_name = 'dispositivo'
        verbose_name_plural = 'dispositivos'

    def __str__(self):
        return f'{self.user.email} — {self.user_agent[:40] or "?"} ({self.ip_address})'
