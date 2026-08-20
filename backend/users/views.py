from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import (
    EmailTokenObtainPairSerializer,
    EmailTokenRefreshSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    ResendCodeSerializer,
    UpdateTimezoneSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — crea la cuenta y envía el código de verificación."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {'detail': 'Cuenta creada. Revisa tu correo para el código de verificación.'},
            status=status.HTTP_201_CREATED,
        )


class VerifyEmailView(APIView):
    """POST /api/auth/verify-email/ — confirma el código y activa la cuenta."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'verify-email'

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Correo verificado correctamente.'})


class ResendCodeView(APIView):
    """POST /api/auth/resend-code/ — reenvía el código de verificación."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'resend-code'

    def post(self, request):
        serializer = ResendCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Código reenviado.'})


class PasswordResetRequestView(APIView):
    """POST /api/auth/password-reset/ — solicita el código para resetear la contraseña."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'password-reset'

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Si el correo existe, se envió un código para restablecer la contraseña.'})


class PasswordResetConfirmView(APIView):
    """POST /api/auth/password-reset/confirm/ — confirma el código y cambia la contraseña."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'password-reset-confirm'

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Contraseña actualizada correctamente.'})


class EmailTokenObtainPairView(TokenObtainPairView):
    """POST /api/auth/login/ — login con email+password, emite JWT."""

    serializer_class = EmailTokenObtainPairSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'


class EmailTokenRefreshView(TokenRefreshView):
    """POST /api/token/refresh/ — igual que el refresh estándar de SimpleJWT,
    pero re-chequea `is_blocked` (ver EmailTokenRefreshSerializer)."""

    serializer_class = EmailTokenRefreshSerializer


class MeView(APIView):
    """GET /api/auth/me/ — perfil del usuario autenticado.
    PATCH /api/auth/me/ — ajusta el huso horario (usado para localizar el
    recordatorio de sesión en vivo, ver `live_sessions`)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UpdateTimezoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.timezone = serializer.validated_data['timezone']
        request.user.save(update_fields=['timezone'])
        return Response(UserSerializer(request.user).data)
