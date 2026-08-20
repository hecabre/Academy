# API Documentation — Academy by Dentarios

Documentación de referencia de la API REST (`backend/`, Django REST
Framework). Es un documento generado a partir del código real (agosto 2026)
— si algo cambia en el código y no aquí, el código manda; avisa para
actualizar este archivo.

## Base

- **Base URL (desarrollo):** `http://localhost:8000/api/`
- **Formato:** JSON en ambas direcciones, salvo donde se indique lo contrario
  (el webhook de Stripe y el streaming HLS).
- **Autenticación:** JWT (access + refresh) vía
  [`djangorestframework-simplejwt`](https://django-rest-framework-simplejwt.readthedocs.io/).
  No se usan cookies de sesión para la API — todo es stateless por header.

### Header de autenticación

```
Authorization: Bearer <access_token>
```

- El **access token** dura **30 minutos** (`ACCESS_TOKEN_LIFETIME`).
- El **refresh token** dura **7 días** (`REFRESH_TOKEN_LIFETIME`), y con
  cada uso se **rota**: `POST /api/token/refresh/` devuelve un refresh
  token nuevo y deja el usado en una blacklist (`ROTATE_REFRESH_TOKENS` +
  `BLACKLIST_AFTER_ROTATION`) — no se puede reutilizar un refresh token ya
  canjeado.
- **Sesión única activa**: al hacer login, todos los refresh tokens
  anteriores del usuario quedan en la blacklist — solo puede haber una
  sesión vigente a la vez por cuenta. Ver `users.access_control.
  enforce_single_session`.
- Confirmar un **reset de contraseña** también blacklistea todos los
  refresh tokens del usuario (ver `revoke_all_sessions`) — no solo el
  login con la contraseña vieja queda bloqueado, cualquier sesión abierta
  se cierra.
- No hay cookies involucradas en ningún endpoint de autenticación — el
  cliente (frontend) es responsable de guardar `access`/`refresh` y
  mandarlos en el header.

### Formato de error estándar (DRF)

Cualquier validación fallida (`serializer.is_valid(raise_exception=True)`)
responde **400** con esta forma:

```json
{ "campo": ["mensaje de error"] }
```

o, si el error no es de un campo específico:

```json
{ "non_field_errors": ["mensaje de error"] }
```

Errores de permisos/autenticación usan el formato estándar de DRF:

```json
{ "detail": "mensaje" }
```

| Status | Significado |
|---|---|
| 400 | Body/query params inválidos (`serializer.is_valid` falló) |
| 401 | Sin autenticar / token ausente, inválido o expirado |
| 403 | Autenticado pero sin permiso (no es staff, no está inscrito, etc.) |
| 404 | El recurso no existe (o, para cursos borrados/en borrador, "no existe" para quien no tiene permiso de verlo) |
| 429 | Throttling — demasiadas peticiones en la ventana de tiempo |

### Throttling (límites de tasa)

Algunos endpoints tienen un límite de peticiones por IP (o por usuario si
está autenticado), además del límite general de DRF:

| Scope | Límite | Endpoint |
|---|---|---|
| `register` | 5/hora | `POST /api/auth/register/` |
| `login` | 10/min | `POST /api/auth/login/` |
| `verify-email` | 10/hora | `POST /api/auth/verify-email/` |
| `resend-code` | 3/hora | `POST /api/auth/resend-code/` |
| `password-reset` | 3/hora | `POST /api/auth/password-reset/` |
| `password-reset-confirm` | 10/hora | `POST /api/auth/password-reset/confirm/` |
| `checkout` | 20/hora | `POST /api/payments/checkout/` |

Al superar el límite, la respuesta es `429 Too Many Requests`.

### CORS

`CORS_ALLOWED_ORIGINS` (variable de entorno) define qué orígenes del
navegador pueden llamar a la API. No hay wildcard en producción.

---

## Índice de endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/api/health/` | Pública | Healthcheck |
| POST | `/api/auth/register/` | Pública | Registro |
| POST | `/api/auth/login/` | Pública | Login (JWT) |
| POST | `/api/auth/verify-email/` | Pública | Confirmar código de verificación |
| POST | `/api/auth/resend-code/` | Pública | Reenviar código de verificación |
| POST | `/api/auth/password-reset/` | Pública | Solicitar reset de password |
| POST | `/api/auth/password-reset/confirm/` | Pública | Confirmar reset de password |
| GET | `/api/auth/me/` | JWT | Perfil propio |
| PATCH | `/api/auth/me/` | JWT | Actualizar huso horario |
| POST | `/api/token/refresh/` | Pública (requiere refresh token en el body) | Renovar access token |
| POST | `/api/token/blacklist/` | Pública (requiere refresh token en el body) | Invalidar un refresh token (logout) |
| GET | `/api/courses/` | Pública (staff ve más) | Catálogo de cursos |
| GET | `/api/courses/categories/` | Pública | Lista de categorías |
| GET | `/api/courses/<slug>/` | Pública (staff ve más) | Detalle + temario de un curso |
| DELETE | `/api/courses/<slug>/` | Staff | Borrado suave de un curso |
| GET | `/api/courses/<slug>/progress/` | JWT | % de avance del usuario en el curso |
| GET | `/api/courses/<slug>/lessons/<id>/video/` | JWT + inscrito | URL firmada de reproducción (archivo único) |
| GET | `/api/courses/<slug>/lessons/<id>/hls/<subpath>` | JWT + inscrito (master) / token (resto) | Streaming HLS adaptativo |
| POST | `/api/courses/<slug>/lessons/<id>/complete/` | JWT + inscrito | Marcar lección como completada |
| POST | `/api/courses/enroll/` | Staff | Inscribir manualmente (cortesía, sin pago) |
| POST | `/api/courses/materials/` | Staff | Anexar material a un curso/lección |
| GET | `/api/courses/materials/<id>/download/` | JWT + inscrito | URL de descarga de un material |
| POST | `/api/payments/checkout/` | Pública* | Iniciar compra (Stripe Checkout) |
| POST | `/api/payments/webhook/` | Firma de Stripe (no JWT) | Webhook de Stripe |
| POST | `/api/payments/manual-orders/` | Staff | Alta manual de pago (depósito/transferencia) |
| GET | `/api/payments/analytics/` | Staff | Analítica de ventas |
| POST | `/api/uploads/presign/` | Staff | Solicitar subida directa a R2 |
| POST | `/api/uploads/complete/` | Staff | Cerrar un multipart upload (video) |
| POST | `/api/uploads/confirm/` | Staff | Confirmar upload simple (imagen/documento) |
| GET | `/api/uploads/<id>/status/` | Staff | Estado de un upload |
| GET | `/api/uploads/<id>/playback-url/` | Staff | URL firmada de un archivo privado |
| POST | `/api/uploads/abort/` | Staff | Cancelar una subida en curso |

\* `checkout` es pública a nivel de permiso HTTP, pero el body la restringe:
sin sesión iniciada solo se puede comprar un curso de un solo día
(`Course.is_one_day_event`), con `guest_email`/`guest_name` obligatorios.

---

## `users` — autenticación y cuenta

### `POST /api/auth/register/`
**Auth:** Pública · **Throttle:** `register`, 5/hora

Crea la cuenta (sin verificar) y envía un código de verificación por correo.

**Body:**
```json
{
  "email": "alumno@example.com",
  "first_name": "Ana",
  "last_name": "Pérez",
  "phone": "5555555555",
  "password": "Contraseña123!",
  "timezone": "America/Bogota"
}
```
- `timezone` es **opcional**, default `"America/Mexico_City"`. Debe ser un
  nombre de zona horaria IANA válido (`zoneinfo.available_timezones()`).
- `password` se valida con los validadores estándar de Django
  (`validate_password`).
- `email` se normaliza a minúsculas; rechaza si ya existe una cuenta.

**Respuesta 201:**
```json
{ "detail": "Cuenta creada. Revisa tu correo para el código de verificación." }
```

---

### `POST /api/auth/verify-email/`
**Auth:** Pública · **Throttle:** `verify-email`, 10/hora

**Body:**
```json
{ "email": "alumno@example.com", "code": "482913" }
```
Código de 6 dígitos, expira 15 minutos después de generado, un solo uso.
Al confirmar, dispara el correo de bienvenida (async, Celery).

**Respuesta 200:**
```json
{ "detail": "Correo verificado correctamente." }
```

---

### `POST /api/auth/resend-code/`
**Auth:** Pública · **Throttle:** `resend-code`, 3/hora

**Body:** `{ "email": "alumno@example.com" }`

No hace nada (pero responde 200 igual) si la cuenta ya está verificada.

---

### `POST /api/auth/login/`
**Auth:** Pública · **Throttle:** `login`, 10/min

**Body:**
```json
{ "email": "alumno@example.com", "password": "Contraseña123!" }
```

**Validaciones, en orden:**
1. Credenciales correctas (401 si no).
2. Cuenta verificada (400 si no).
3. Cuenta no bloqueada — `User.is_blocked` (400 si está bloqueada).
4. Límite de dispositivos: máximo **3** dispositivos distintos
   (`sha256(IP + User-Agent)`) por cuenta — un dispositivo nuevo cuando ya
   hay 3 responde 400 pidiendo cerrar sesión en otro lado.
5. Al pasar todo: blacklistea cualquier refresh token anterior (sesión
   única activa) y manda una alerta de "nuevo inicio de sesión" por correo.

**Respuesta 200:**
```json
{
  "access": "<jwt>",
  "refresh": "<jwt>",
  "user": {
    "id": 1,
    "email": "alumno@example.com",
    "first_name": "Ana",
    "last_name": "Pérez",
    "phone": "5555555555",
    "is_verified": true,
    "date_joined": "2026-01-01T00:00:00Z",
    "timezone": "America/Bogota"
  }
}
```

---

### `POST /api/auth/password-reset/`
**Auth:** Pública · **Throttle:** `password-reset`, 3/hora

**Body:** `{ "email": "alumno@example.com" }`

Siempre responde 200 exista o no la cuenta (no filtra qué correos están
registrados):
```json
{ "detail": "Si el correo existe, se envió un código para restablecer la contraseña." }
```

---

### `POST /api/auth/password-reset/confirm/`
**Auth:** Pública · **Throttle:** `password-reset-confirm`, 10/hora

**Body:**
```json
{ "email": "alumno@example.com", "code": "482913", "new_password": "NuevaContraseña123!" }
```

Al confirmar: cambia la contraseña, consume el código, y **blacklistea
todas** las sesiones (refresh tokens) del usuario — incluida cualquiera
que no haya iniciado este flujo (ej. un token robado).

---

### `GET /api/auth/me/`
**Auth:** JWT (`IsAuthenticated`)

Devuelve el perfil del usuario autenticado (mismo shape que el `user` del
login).

### `PATCH /api/auth/me/`
**Auth:** JWT (`IsAuthenticated`)

**Body:** `{ "timezone": "America/Bogota" }`

Único campo editable por este endpoint. Usado para que el recordatorio de
sesión en vivo (`live_sessions`) llegue en la hora local de cada quien.

---

### `POST /api/token/refresh/`
**Auth:** Pública (el refresh token en el body ES la credencial)

**Body:** `{ "refresh": "<jwt>" }`

**Respuesta 200:** `{ "access": "<jwt>", "refresh": "<jwt nuevo>" }`
(rotación: el refresh usado queda en la blacklist). Re-chequea
`is_blocked` — una cuenta bloqueada después de emitido el refresh no puede
seguir sacando access tokens nuevos.

### `POST /api/token/blacklist/`
**Auth:** Pública (el refresh token en el body ES la credencial)

**Body:** `{ "refresh": "<jwt>" }` — endpoint estándar de SimpleJWT para
invalidar manualmente un refresh token (logout explícito).

---

## `courses` — catálogo, temario, inscripción

### `GET /api/courses/`
**Auth:** Pública. Si el usuario autenticado es staff, también ve
cursos en `draft`.

**Query params (opcionales, validados):**
| Param | Tipo | Nota |
|---|---|---|
| `category` | slug | 400 si no tiene forma de slug |
| `level` | `beginner`\|`advanced`\|`expert` | 400 si no es uno de esos tres |

**Respuesta 200** (lista, sin paginar):
```json
[
  {
    "id": 1, "slug": "google-ads-basico", "title": "Google Ads Básico",
    "short_description": "...", "thumbnail_url": "https://media.dentarios.com.mx/...",
    "categories": [{ "id": 1, "name": "Google Ads", "slug": "google-ads" }],
    "level": "beginner", "price": "1500.00", "status": "published",
    "is_presential": false, "presential_price": null,
    "is_live": true, "live_price": "1800.00",
    "is_one_day_event": false
  }
]
```

---

### `GET /api/courses/categories/`
**Auth:** Pública. Sin paginación.

**Respuesta 200:** `[{ "id": 1, "name": "Marketing", "slug": "marketing" }, ...]`

---

### `GET /api/courses/<slug>/`
**Auth:** Pública (borradores solo visibles a staff). Cursos borrados
(`deleted_at` no nulo) responden **404** para cualquiera, incluido staff.

**Respuesta 200:** todo lo del catálogo, más:
```json
{
  "description": "...",
  "presential_seats_available": null,
  "live_seats_available": 3,
  "modules": [
    {
      "id": 1, "title": "Módulo 1", "order": 1,
      "lessons": [
        {
          "id": 1, "title": "Introducción", "order": 1,
          "has_video": true, "completed": false,
          "materials": [{ "id": 1, "title": "Guía PDF", "order": 0 }]
        }
      ]
    }
  ],
  "materials": [],
  "is_enrolled": false
}
```
- `completed` siempre `false` si no hay JWT.
- `is_enrolled` requiere estar autenticado; siempre `false` para anónimos.
- `*_seats_available`: `null` si esa modalidad no está activa en el curso.

---

### `DELETE /api/courses/<slug>/`
**Auth:** JWT + staff (`IsAdminUser`)

**Borrado suave** (`Course.deleted_at = now()`) — nunca borra la fila ni
las `Enrollment`/`Order` que la referencian. Además archiva el
Product/todos los Price de Stripe del curso (deja de poder comprarse por
un link viejo). El curso desaparece del catálogo/detalle y ya no se puede
comprar ni inscribir gente nueva.

**Respuesta:** `204 No Content`. `404` si el curso ya estaba borrado o no
existe.

> El borrado **real** (permanente) solo existe desde `/admin/`, y está
> bloqueado ahí si el curso tiene inscripciones activas.

---

### `GET /api/courses/<slug>/progress/`
**Auth:** JWT (`IsAuthenticated`). 403 si no está inscrito.

**Respuesta 200:**
```json
{ "total_lessons": 10, "completed_lessons": 4, "percent": 40.0 }
```

---

### `GET /api/courses/<slug>/lessons/<lesson_id>/video/`
**Auth:** JWT + inscrito en el curso (`IsEnrolledInCourse`) — o staff.

URL firmada de lectura temporal para el archivo de video original (un solo
archivo, sin adaptación de calidad).

**Respuesta 200:**
```json
{
  "playback_url": "https://<r2-endpoint>/...(firmada)...",
  "expires_in": 600,
  "hls_master_url": "http://localhost:8000/api/courses/google-ads/lessons/1/hls/master.m3u8"
}
```
- `expires_in`: segundos de validez de `playback_url` (10 min).
- `hls_master_url` **solo aparece** si el video ya tiene la versión HLS
  adaptativa lista (`Upload.hls_status == "ready"`) — ver el endpoint de
  abajo. El player debería preferir esta URL sobre `playback_url` cuando
  esté disponible (permite elegir/adaptar calidad 360p/480p/720p/1080p).
- 404 si la lección no tiene video o no está confirmado.

---

### `GET /api/courses/<slug>/lessons/<lesson_id>/hls/<subpath>`
**Auth:** dos modos, según la petición:

1. **Primera petición** (`subpath = master.m3u8`, sin `?token=`): exige JWT
   + estar inscrito, igual que el resto de la API.
2. **Peticiones siguientes** (`subpath` = cualquier sub-playlist o
   segmento, ej. `720p/playlist.m3u8` o `720p/segment_003.ts`, con
   `?token=<token>`): el token reemplaza al JWT — ver por qué abajo.

**Por qué existe el token:** un reproductor HLS resuelve el manifest y
cada segmento como peticiones GET normales a URLs relativas — nunca
reenvían el header `Authorization` original, y Safari (HLS nativo) ni
siquiera soporta headers custom. Por eso la autorización real ocurre una
sola vez, al pedir `master.m3u8`, y ese manifest se devuelve reescrito con
un token de reproducción firmado (`django.core.signing`, HMAC con
`SECRET_KEY`) anexado a cada línea — así el navegador arrastra la
autorización en cada petición siguiente sin que el reproductor tenga que
hacer nada especial.

**Query params:**
| Param | Cuándo | Nota |
|---|---|---|
| `token` | Sub-playlists y segmentos | Firmado, expira en `HLS_TOKEN_EXPIRES_IN` (4 horas) |

**Respuestas:**
- `master.m3u8` / cualquier `*.m3u8`: `200`, `Content-Type:
  application/vnd.apple.mpegurl`, body = manifest con cada línea de
  contenido reescrita con `?token=...`.
- `*.ts`: `200`, `Content-Type: video/mp2t`, body = bytes crudos del
  segmento.
- `403`: token ausente/inválido/expirado (en la rama de sub-playlist/segmento).
- `404`: la lección no tiene video, o el video todavía no tiene HLS listo
  (`hls_status != "ready"` — puede estar `pending`, `processing` o
  `failed`; ver más abajo el ciclo de vida del transcode).
- `400`: intento de path traversal (`..` o `/` inicial en `subpath`).

**Calidades generadas:** 360p, 480p, 720p, 1080p — se omiten las que
excedan la resolución original del archivo subido (nunca se sube de
escala). Ver `uploads.hls.transcode_to_hls`.

---

### `POST /api/courses/<slug>/lessons/<lesson_id>/complete/`
**Auth:** JWT + inscrito en el curso.

Sin body. Marca (o re-marca) la lección como completada para el usuario
actual.

**Respuesta 200:** `{ "detail": "Lección marcada como completada." }`

---

### `POST /api/courses/enroll/`
**Auth:** JWT + staff (`IsAdminUser`)

Inscribe a una cuenta existente **sin pago** (cortesías, o activar acceso
manualmente tras confirmar una transferencia bancaria fuera de Stripe).

**Body:**
```json
{ "email": "alumno@example.com", "course_slug": "google-ads-basico", "modality": "standard" }
```
- `modality`: `standard` (default) \| `presential` \| `live`. Rechaza si el
  curso no tiene esa modalidad activa.
- Sí valida cupo (a diferencia del alta manual de pago, ver `payments`).
- Idempotente: si ya existía la inscripción, la reactiva.

**Respuesta 200:** `{ "id": 1, "status": "active", "modality": "standard" }`

---

### `POST /api/courses/materials/`
**Auth:** JWT + staff (`IsAdminUser`, cualquier staff, no solo superusuario)

Anexa un `Upload` ya confirmado como material de apoyo. Exactamente uno de
`course_slug`/`lesson_id`, no ambos.

**Body:**
```json
{
  "upload_id": 42,
  "title": "Guía de referencia",
  "order": 0,
  "course_slug": "google-ads-basico"
}
```
o, para un material de lección puntual:
```json
{ "upload_id": 42, "title": "Ejercicio", "lesson_id": 7 }
```

**Respuesta 201:** `{ "id": 1, "title": "Guía de referencia", "order": 0 }`

---

### `GET /api/courses/materials/<material_id>/download/`
**Auth:** JWT + inscrito en el curso del material (directo o vía lección).

**Respuesta 200:** `{ "download_url": "https://..." }` — URL directa si el
archivo es público, firmada de corta duración si es privado.

---

## `payments` — cobro y órdenes

### `POST /api/payments/checkout/`
**Auth:** Pública a nivel de permiso HTTP (`AllowAny`) — pero el body
exige cuenta salvo excepción. **Throttle:** `checkout`, 20/hora.

**Body:**
```json
{ "course_slug": "seminario-un-dia", "modality": "live" }
```
o, sin sesión iniciada (solo si el curso es `is_one_day_event`):
```json
{
  "course_slug": "seminario-un-dia", "modality": "live",
  "guest_email": "invitado@example.com", "guest_name": "Juan Pérez"
}
```
- `modality`: `standard` (default) \| `presential` \| `live`.
- Sin JWT: 400 si el curso no es de un solo día; si lo es, exige
  `guest_email`/`guest_name`.
- 400 si ya existe una inscripción activa (con cuenta) al mismo curso.
- 400 si no hay cupo disponible en la modalidad (chequeo informativo, no
  atómico — el chequeo real que previene sobreventa pasa al confirmarse el
  pago).

**Respuesta 201:**
```json
{ "checkout_url": "https://checkout.stripe.com/pay/cs_test_..." }
```
El frontend debe redirigir al usuario a esa URL. El acceso (`Enrollment`)
**no** se activa aquí — solo cuando Stripe confirma el pago vía webhook.

---

### `POST /api/payments/webhook/`
**Auth:** ninguna JWT — la única validación es la **firma HMAC** de Stripe.

**Headers requeridos:**
```
Stripe-Signature: t=<timestamp>,v1=<firma>
```

**Body:** el payload crudo que manda Stripe (bytes, no se parsea antes de
verificar la firma — cualquier re-serialización rompería la verificación).

**Respuesta:**
- `400` si la firma es inválida o falta el header:
  `{ "detail": "Firma inválida." }`
- `200` `{ "received": true }` en cualquier otro caso (incluido "orden
  desconocida", para que Stripe no siga reintentando algo que nunca va a
  resolverse).

**Eventos manejados:**
- `checkout.session.completed`: inscribe al comprador (atómico, respeta
  cupo) y marca la orden `paid`; si el cupo ya se agotó o el curso se
  borró en el camino, la deja en `needs_review` sin inscribir a nadie de
  más. Idempotente (un evento reenviado no duplica nada).
- `checkout.session.expired` / `checkout.session.async_payment_failed`:
  marca la orden `failed`.

Este endpoint está pensado para que lo llame **Stripe**, no un cliente
normal — no tiene sentido probarlo manualmente sin reproducir la firma.

---

### `POST /api/payments/manual-orders/`
**Auth:** JWT + staff (`IsAdminUser`)

Da de alta una compra pagada **fuera** de Stripe (depósito/transferencia
bancaria) — típico en seminarios presenciales. Crea la orden ya `paid` y
la inscripción en una sola transacción, **sin** chequear cupo (ya se
pagó). Siempre queda como invitado (no se liga a una cuenta existente
aunque el correo coincida).

**Body:**
```json
{
  "course_slug": "seminario-presencial",
  "modality": "presential",
  "email": "alumno@example.com",
  "name": "Juan Pérez",
  "phone": "5555555555",
  "amount": 2000,
  "send_email": true
}
```
- `phone`, `amount`, `send_email` son opcionales (`amount` default: precio
  de catálogo de esa modalidad si se omite; `send_email` default `true`).

**Respuesta 201:** el `Order` creado (ver shape en `OrderSerializer` abajo).

---

### `GET /api/payments/analytics/`
**Auth:** JWT + staff (`IsAdminUser`)

**Respuesta 200:**
```json
{
  "courses": [
    { "course_id": 1, "course_slug": "google-ads-basico", "title": "...", "purchases": 12, "revenue": "18000.00" }
  ],
  "categories": [
    { "category_id": 1, "category_slug": "google-ads", "name": "Google Ads", "purchases": 12, "revenue": "18000.00" }
  ],
  "total_purchases": 12,
  "total_revenue": 18000.00
}
```
Solo cuenta órdenes `paid`. Una compra suma en **cada** categoría del
curso comprado (no se reparte entre varias).

**`OrderSerializer`** (usado en la respuesta de `manual-orders`, no expone
más de esto en ningún endpoint de lectura pública de órdenes — no hay
`GET` de listado de órdenes hoy):
```json
{
  "id": 1, "user": 3, "guest_email": "", "guest_name": "", "guest_phone": "",
  "course": 1, "course_title": "Google Ads Básico", "modality": "standard",
  "amount": "1500.00", "currency": "mxn", "status": "paid",
  "payment_method": "card", "created_at": "...", "paid_at": "..."
}
```

---

## `uploads` — subida de archivos (solo staff)

Todos los endpoints de `uploads` requieren **JWT + staff**
(`IsAdminUser`) — es el mecanismo interno del panel de administración
para subir banners, videos de lección, y materiales, nunca algo que use
un alumno.

**Tipos y límites permitidos:**
| Kind | Content-Type | Tamaño máx | Otras validaciones |
|---|---|---|---|
| Imagen | `image/jpeg`, `image/png`, `image/webp` | 25 MB | ≤1920×1080px |
| Video | `video/mp4` | 30 GB | ≤3840×2160px (4K), firma de archivo MP4 real |
| Documento | `application/pdf` | 50 MB | firma `%PDF-` real |

### `POST /api/uploads/presign/`
Genera lo necesario para subir directo a R2 (el backend nunca ve los
bytes).

**Body:**
```json
{
  "filename": "leccion-1.mp4",
  "content_type": "video/mp4",
  "size": 524288000,
  "folder": "courses",
  "visibility": "private"
}
```
- `folder`: `courses` (default) \| `avatars` \| `materials`.
- `visibility`: `public` (default) \| `private`. Decide el bucket físico.

**Respuesta (imagen/documento) 200:**
```json
{ "id": 1, "key": "courses/uuid-leccion-1.mp4", "upload_url": "https://..." }
```
El cliente hace `PUT` directo a `upload_url` con el archivo.

**Respuesta (video) 200:**
```json
{
  "id": 2, "key": "courses/uuid-leccion-1.mp4",
  "multipart_upload_id": "...",
  "parts": [{ "part_number": 1, "url": "https://..." }, ...]
}
```
El cliente sube cada parte (100 MB c/u) con `PUT` a su URL, guarda el
`ETag` que devuelve R2 en cada respuesta, y cierra con `/complete/`.

---

### `POST /api/uploads/complete/`
Cierra un multipart upload de video ya subido, y encola la validación
(Celery: firma de archivo, dimensiones, `ffprobe`).

**Body:**
```json
{
  "id": 2,
  "parts": [{ "part_number": 1, "etag": "\"abc123\"" }, { "part_number": 2, "etag": "\"def456\"" }]
}
```

**Respuesta 200:** `{ "id": 2, "status": "validating" }`

Al confirmarse como video válido, se encola automáticamente el transcode a
HLS adaptativo (`hls_status` pasa de `not_applicable` a `pending` →
`processing` → `ready`/`failed`).

---

### `POST /api/uploads/confirm/`
Igual que `/complete/` pero para imágenes/documentos subidos con `PUT` simple.

**Body:** `{ "id": 1 }`

**Respuesta 200:** `{ "id": 1, "status": "validating" }`

---

### `GET /api/uploads/<id>/status/`
Polling hasta que `status` sea `confirmed` o `rejected`.

**Respuesta 200:**
```json
{ "id": 1, "status": "confirmed", "visibility": "public", "public_url": "https://media.dentarios.com.mx/..." }
```
- `public_url` solo aparece si `status=confirmed` y `visibility=public`.
- `detail` (motivo del rechazo) solo aparece si `status=rejected`.

---

### `GET /api/uploads/<id>/playback-url/`
URL de lectura firmada de corta duración (10 min) para un archivo del
bucket privado ya confirmado.

**Respuesta 200:** `{ "playback_url": "https://...", "expires_in": 600 }`

---

### `POST /api/uploads/abort/`
Cancela una subida en curso (aborta el multipart en R2, o borra el objeto
si ya se había subido).

**Body:** `{ "id": 1 }`

**Respuesta 200:** `{ "detail": "Subida cancelada." }`

---

## Otros

### `GET /api/health/`
**Auth:** Pública. Sin body. `{ "status": "ok" }` — usado por el
healthcheck de `compose.yml`.

### `/admin/`
Panel de administración de Django (no es parte de la API REST, HTML). Solo
`is_staff`/`is_superuser`. Incluye gestión de cursos, usuarios,
dispositivos, órdenes, uploads, y **auditoría de solo lectura**
(`audit.AuditLog` — quién cambió qué en `users_user`/`courses_course`,
incluido cambio de contraseña sin exponer el hash; ver
`ARCHITECTURE_PLAN.md`).

---

## Notas para quien construya el frontend

1. **Guardar `access`/`refresh` de forma segura** (no hay cookies HttpOnly
   acá — es responsabilidad del cliente). Refrescar antes de que expire el
   access token (30 min) usando `/api/token/refresh/`, y si ese refresh
   también falla (401 `"Token is blacklisted"` o similar), forzar
   re-login: puede significar que se inició sesión en otro dispositivo
   (sesión única activa) o que se reseteó la contraseña.
2. **Reproducción de video**: preferir `hls_master_url` (calidad
   adaptativa) sobre `playback_url` cuando esté presente. Si se usa
   `hls.js`, no hace falta configurar headers custom — el token va en la
   URL. Si el navegador soporta HLS nativo (Safari), un `<video src=
   hls_master_url>` directo ya funciona.
3. **Manejo de 403 vs 404** en cursos: un curso en borrador o borrado
   responde 404 (no 403) para quien no tiene permiso de verlo — no filtra
   si existe o no.
4. **Guests (compra sin cuenta)**: solo aplica a
   `Course.is_one_day_event`. El resto del catálogo siempre requiere
   `Authorization` header para comprar/inscribirse.
