import hashlib

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from .models import Device

User = get_user_model()


def _fingerprint(ip_address, user_agent):
    return hashlib.sha256(f'{ip_address}|{user_agent}'.encode()).hexdigest()


def register_device(user, ip_address, user_agent):
    """Registra el dispositivo del login actual (ver `Device`). Si ya lo
    conocíamos (mismo IP + user-agent), solo actualiza `last_login`. Si es
    uno nuevo y la cuenta ya tiene `settings.MAX_DEVICES_PER_USER`
    dispositivos, rechaza el login — hay que cerrar sesión en otro
    dispositivo antes de entrar en uno nuevo, en vez de expulsar al más
    viejo en silencio.

    Corre bajo `select_for_update()` sobre la fila del usuario para que dos
    logins casi simultáneos desde dos dispositivos nuevos no lean el mismo
    conteo y ambos pasen el límite.
    """
    fingerprint = _fingerprint(ip_address, user_agent)

    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)

        device = Device.objects.filter(user=user, fingerprint=fingerprint).first()
        if device is not None:
            device.save(update_fields=['last_login'])
            return device

        if Device.objects.filter(user=user).count() >= settings.MAX_DEVICES_PER_USER:
            raise serializers.ValidationError(
                f'Alcanzaste el máximo de {settings.MAX_DEVICES_PER_USER} dispositivos con sesión activa. '
                'Cierra sesión en otro dispositivo para continuar.',
            )

        return Device.objects.create(user=user, fingerprint=fingerprint, ip_address=ip_address, user_agent=user_agent)


def _blacklist_outstanding_tokens(user, exclude_jti=None):
    stale_tokens = OutstandingToken.objects.filter(user=user, blacklistedtoken__isnull=True)
    if exclude_jti is not None:
        stale_tokens = stale_tokens.exclude(jti=exclude_jti)
    BlacklistedToken.objects.bulk_create(
        (BlacklistedToken(token=token) for token in stale_tokens), ignore_conflicts=True,
    )


def enforce_single_session(user, current_jti):
    """Solo puede haber una sesión (refresh token) activa a la vez por
    usuario — iniciar sesión en un dispositivo nuevo (dentro del límite de
    `register_device`) cierra la sesión de cualquier otro. Pone en la
    blacklist todos los `OutstandingToken` del usuario salvo el que se
    acaba de emitir; sin esto, un refresh token viejo (vigente hasta 7 días)
    seguiría emitiendo access tokens indefinidamente aunque el usuario haya
    vuelto a iniciar sesión en otro lado."""
    _blacklist_outstanding_tokens(user, exclude_jti=current_jti)


def revoke_all_sessions(user):
    """Blacklistea todo refresh token vigente del usuario, sin excepción —
    usado al confirmar un reset de contraseña (`PasswordResetConfirmSerializer`):
    si alguien más tenía una sesión abierta (token robado, dispositivo
    perdido), cambiar la contraseña debe expulsarlo también, no solo
    bloquear logins nuevos con la contraseña vieja."""
    _blacklist_outstanding_tokens(user)
