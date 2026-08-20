import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

from .access_control import enforce_single_session, register_device, revoke_all_sessions
from .models import EmailVerificationCode, validate_timezone
from .tasks import send_login_alert_email_task, send_welcome_email_task
from .utils import get_client_ip, send_password_reset_email, send_verification_email

User = get_user_model()

logger = logging.getLogger(__name__)


class UserSerializer(serializers.ModelSerializer):
    """Representación pública del usuario (perfil, respuesta de login)."""

    class Meta:
        model = User
        fields = (
            'id', 'email', 'first_name', 'last_name', 'phone', 'is_verified',
            'is_staff', 'date_joined', 'timezone',
        )
        # `read_only_fields = fields` es lo que blinda esto contra
        # escalado de privilegios: este serializer nunca se usa para
        # deserializar un payload de entrada (solo para representar al
        # usuario ya guardado en login/`/me/`), así que `is_staff` sale
        # siempre del valor real en la base de datos, jamás de algo que
        # el cliente pueda mandar.
        read_only_fields = fields


class UpdateTimezoneSerializer(serializers.Serializer):
    """Body de PATCH /api/auth/me/ — la persona ajusta su huso horario
    (ej. alguien en Panamá o Colombia comprando un curso en vivo pensado en
    hora de CDMX) para que el recordatorio de sesión en vivo
    (`live_sessions`) le llegue con su hora local, no la de la empresa."""

    timezone = serializers.CharField(validators=[validate_timezone])


class RegisterSerializer(serializers.ModelSerializer):
    """Crea la cuenta (sin verificar) y dispara el correo con el código
    de verificación."""

    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'phone', 'password', 'timezone')

    def validate_email(self, value):
        """Normaliza a minúsculas y rechaza emails ya registrados."""
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('Ya existe una cuenta con este correo.')
        return value

    def create(self, validated_data):
        """Guarda el usuario y genera+envía el primer código de verificación.

        El `User` se construye con campos explícitos (nunca con
        `User(**validated_data)`): si algún día un campo sensible
        (is_staff, is_superuser, groups...) se cuela en `fields` del
        serializer, no debe llegar al constructor como mass assignment."""
        password = validated_data.pop('password')
        user = User(
            email=validated_data['email'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            phone=validated_data['phone'],
            # `timezone` es opcional en el serializer (el modelo tiene
            # default); si no vino en el payload se usa el mismo default.
            timezone=validated_data.get('timezone') or 'America/Mexico_City',
        )
        user.set_password(password)
        user.save()

        code = EmailVerificationCode.generate_code()
        EmailVerificationCode.objects.create(
            user=user, code=code, purpose=EmailVerificationCode.PURPOSE_EMAIL_VERIFICATION,
        )
        send_verification_email(user, code)
        return user


class VerifyEmailSerializer(serializers.Serializer):
    """Valida el código de verificación de registro y marca la cuenta como
    verificada; dispara el correo de bienvenida al confirmar."""

    email = serializers.EmailField()
    code = serializers.CharField(max_length=6)

    def validate(self, attrs):
        """Busca el código vigente para ese email/código y lo deja en
        `attrs` junto con el usuario, para que `save()` no repita la consulta.
        Cuenta inexistente, ya verificada, o código incorrecto responden
        exactamente el mismo mensaje: distinguirlos permitiría enumerar
        cuentas registradas (probando emails al azar) o su estado de
        verificación."""
        email = attrs['email'].lower()
        generic_error = 'Código inválido o expirado.'

        user = User.objects.filter(email=email).first()
        if user is None or user.is_verified:
            raise serializers.ValidationError(generic_error)

        verification = user.verification_codes.filter(
            code=attrs['code'], purpose=EmailVerificationCode.PURPOSE_EMAIL_VERIFICATION,
        ).first()
        if not verification or not verification.is_valid():
            raise serializers.ValidationError(generic_error)

        attrs['user'] = user
        attrs['verification'] = verification
        return attrs

    def save(self, **kwargs):
        """Marca el usuario como verificado, consume el código, y encola el
        correo de bienvenida (no bloquea la respuesta HTTP)."""
        user = self.validated_data['user']
        verification = self.validated_data['verification']

        user.is_verified = True
        user.save(update_fields=['is_verified'])

        verification.is_used = True
        verification.save(update_fields=['is_used'])

        send_welcome_email_task.delay(user.id)

        return user


class ResendCodeSerializer(serializers.Serializer):
    """Genera y envía un nuevo código de verificación (no invalida los
    anteriores, simplemente crea uno más). Siempre responde éxito exista o
    no la cuenta (igual que `PasswordResetRequestSerializer`) para no
    revelar qué correos están registrados."""

    email = serializers.EmailField()

    def validate_email(self, value):
        return value.lower()

    def save(self, **kwargs):
        """No hace nada si la cuenta no existe o ya está verificada."""
        email = self.validated_data['email']
        user = User.objects.filter(email=email).first()

        if user is None or user.is_verified:
            return user

        code = EmailVerificationCode.generate_code()
        EmailVerificationCode.objects.create(
            user=user, code=code, purpose=EmailVerificationCode.PURPOSE_EMAIL_VERIFICATION,
        )
        send_verification_email(user, code)
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    """Envía un código de reset si el email existe. Siempre responde éxito
    (ver `save`) para no revelar qué correos están registrados."""

    email = serializers.EmailField()

    def save(self, **kwargs):
        email = self.validated_data['email'].lower()
        user = User.objects.filter(email=email).first()

        # No revelamos si el correo existe o no, para no filtrar cuentas registradas.
        if user is not None:
            code = EmailVerificationCode.generate_code()
            EmailVerificationCode.objects.create(
                user=user, code=code, purpose=EmailVerificationCode.PURPOSE_PASSWORD_RESET,
            )
            send_password_reset_email(user, code)
        return user


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Valida el código de reset y cambia la contraseña."""

    email = serializers.EmailField()
    code = serializers.CharField(max_length=6)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])

    def validate(self, attrs):
        """Mismo mensaje de error para 'cuenta no existe' y 'código inválido':
        no queremos filtrar si un email está registrado."""
        email = attrs['email'].lower()
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError('Código inválido o expirado.')

        verification = user.verification_codes.filter(
            code=attrs['code'], purpose=EmailVerificationCode.PURPOSE_PASSWORD_RESET,
        ).first()
        if not verification or not verification.is_valid():
            raise serializers.ValidationError('Código inválido o expirado.')

        attrs['user'] = user
        attrs['verification'] = verification
        return attrs

    def save(self, **kwargs):
        user = self.validated_data['user']
        verification = self.validated_data['verification']

        user.set_password(self.validated_data['new_password'])
        user.save(update_fields=['password'])

        verification.is_used = True
        verification.save(update_fields=['is_used'])

        # Si alguien más tenía una sesión abierta (token robado, dispositivo
        # perdido — el motivo típico para resetear la contraseña en primer
        # lugar), cambiar la contraseña también debe expulsarlo.
        revoke_all_sessions(user)

        return user


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Login con email+password. Bloquea cuentas no verificadas o marcadas
    como bloqueadas, exige un dispositivo dentro del límite de la cuenta, y
    dispara una alerta de seguridad por correo en cada login exitoso."""

    username_field = User.USERNAME_FIELD

    def validate(self, attrs):
        """`super().validate` ya autentica; aquí se agregan los chequeos de
        cuenta bloqueada, verificación, límite de dispositivos, y la alerta
        de login (IP + user-agent del request)."""
        data = super().validate(attrs)

        if self.user.is_blocked:
            raise serializers.ValidationError('Tu cuenta está bloqueada. Contacta a soporte.')

        if not self.user.is_verified:
            raise serializers.ValidationError('Debes verificar tu correo antes de iniciar sesión.')

        request = self.context.get('request')
        if request is not None:
            ip_address = get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')

            # Primero se valida/registra el dispositivo: si el límite de
            # dispositivos se excede (ValidationError), el login falla SIN
            # haber revocado las sesiones de los demás dispositivos.
            register_device(self.user, ip_address, user_agent)

        current_jti = RefreshToken(data['refresh'])[api_settings.JTI_CLAIM]
        enforce_single_session(self.user, current_jti)

        if request is not None:
            try:
                send_login_alert_email_task.delay(self.user.id, ip_address, user_agent)
            except Exception:
                # El broker caído no debe convertir un login exitoso en un
                # 500 con las sesiones anteriores ya revocadas.
                logger.exception('No se pudo encolar la alerta de login para %s', self.user.id)

        data['user'] = UserSerializer(self.user).data
        return data


class EmailTokenRefreshSerializer(TokenRefreshSerializer):
    """Refresh de access token. Re-chequea `is_blocked` e `is_verified`:
    bloquear o desverificar una cuenta ya logueada no sirve de nada si el
    refresh token (vigente hasta 7 días) sigue emitiendo access tokens sin
    este chequeo."""

    def validate(self, attrs):
        # El user_id se lee ANTES de `super().validate()`: con rotación de
        # refresh tokens (`ROTATE_REFRESH_TOKENS`/`BLACKLIST_AFTER_ROTATION`)
        # ese método ya deja el token entrante en la blacklist, así que
        # volver a parsearlo después lanzaría "Token is blacklisted".
        user_id = RefreshToken(attrs['refresh'])[api_settings.USER_ID_CLAIM]

        data = super().validate(attrs)

        user = User.objects.filter(pk=user_id).first()
        if user is not None and user.is_blocked:
            raise serializers.ValidationError('Tu cuenta está bloqueada. Contacta a soporte.')
        if user is not None and not user.is_verified:
            raise serializers.ValidationError('Debes verificar tu correo antes de continuar.')

        return data
