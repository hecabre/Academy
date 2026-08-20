# Pantallas del frontend — seguimiento de avance

Generado a partir de los endpoints reales en `backend/*/urls.py`. Marca `[x]`
conforme se vaya construyendo cada pantalla en `frontend/src/app/`.

Estado actual del frontend (2026-08-13): `auth/login`, `auth/register`,
`auth/verify`, `auth/forgot-password` y `auth/reset-password` ya están
construidas y conectadas al backend. El resto sigue sin construir.

## Autenticación / cuenta

- [x] Login — `POST /api/auth/login/` (`auth/login`)
- [x] Registro — `POST /api/auth/register/` (`auth/register`, redirige a
      `auth/verify` con el email precargado al terminar)
- [x] Verificar correo (código de 6 dígitos) — `POST /api/auth/verify-email/`
      (`auth/verify`, redirige a `auth/login` al terminar)
- [x] Reenviar código de verificación — `POST /api/auth/resend-code/`
      (botón "Reenviar código" dentro de `auth/verify`)
- [x] Solicitar recuperación de contraseña — `POST /api/auth/password-reset/`
      (`auth/forgot-password`, redirige a `auth/reset-password` con el email
      precargado)
- [x] Confirmar recuperación de contraseña (código + nueva contraseña) —
      `POST /api/auth/password-reset/confirm/` (`auth/reset-password`,
      incluye reenvío de código, redirige a `auth/login` al terminar)
- [ ] Perfil / "mi cuenta" (ver datos, zona horaria) — `GET /api/auth/me/`

## Catálogo y curso (alumno / público)

- [ ] Catálogo de cursos con filtro por categoría y nivel —
      `GET /api/courses/`, `GET /api/courses/categories/`
- [ ] Detalle de curso (temario, módulos, lecciones, precio por
      modalidad standard/presencial/en vivo) — `GET /api/courses/<slug>/`
- [ ] Checkout / compra (Stripe, incluye compra de invitado para eventos
      de un solo día) — `POST /api/payments/checkout/`
- [ ] "Mis cursos" / progreso del curso inscrito —
      `GET /api/courses/<slug>/progress/`
- [ ] Reproductor de lección (video normal o HLS) + marcar lección
      completada — `GET /api/courses/<slug>/lessons/<id>/video/`,
      `.../hls/<subpath>`, `POST .../complete/`
- [ ] Descarga de materiales de la lección —
      `GET /api/courses/materials/<id>/download/`

## Administración (staff)

- [ ] Inscribir alumno manualmente a un curso —
      `POST /api/courses/enroll/`
- [ ] Subir material de curso (con flujo de upload por presign) —
      `POST /api/courses/materials/`, `POST /api/uploads/presign/`,
      `.../confirm/`, `.../complete/`, `.../abort/`,
      `GET .../<id>/status/`, `GET .../<id>/playback-url/`
- [ ] Registrar orden manual (depósito/transferencia) —
      `POST /api/payments/manual-orders/`
- [ ] Dashboard de analítica de ventas —
      `GET /api/payments/analytics/`

## Notas

- **Crear/editar cursos, módulos, lecciones y sesiones en vivo
  (`live_sessions`)**: no tienen endpoint de API propio — por ahora se
  gestionan desde `/admin/` de Django (whitenoise ya sirve sus estáticos).
  No requieren pantalla propia en el frontend salvo que se decida sacarlos
  de `/admin/` más adelante.
- El webhook de Stripe (`/api/payments/webhook/`) y el refresh/blacklist de
  tokens JWT no son pantallas, son backend puro.
- Verificación de correo y reset de password comparten el mismo modelo
  (`EmailVerificationCode`, código de 6 dígitos) — podrían compartir un
  mismo componente de "ingresa el código" en el frontend.
- Infraestructura de auth ya reusable para las pantallas que faltan:
  `useSubmitForm` (validación + submit + errores), `useFormErrors` +
  `FormErrorAlerts` (store global de zustand, montado una sola vez en el
  layout raíz), `handleSubmit` (wrapper de `onSubmit`), `AuthTokenGuard`
  (limpia el access token expirado al cargar la app), y el refresh
  automático de JWT en `utils/axios.ts`.
