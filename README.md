# Courses / Academy

Plataforma de cursos con backend en **Django REST Framework**, frontend en **Next.js**,
un microservicio de correo dedicado (**Express + TypeScript**), tareas asíncronas con
**Celery**, **PostgreSQL** como base de datos, **Redis** como broker/caché, **Stripe**
para pagos y **Cloudflare R2** para almacenamiento de media.

Todo el stack se levanta con **Docker Compose**.

## Requisitos

- Docker
- Docker Compose v2 (`docker compose ...`)

## Puesta en marcha

1. Copia la plantilla de variables de entorno y ajústala:

   ```bash
   cp .env.dev .env
   ```

2. Edita `.env` con tus valores reales (contraseñas, credenciales SMTP, claves de
   Stripe, R2, etc.). Este archivo **no se sube a git**.

3. Levanta el stack:

   ```bash
   docker compose up --build
   ```

4. Servicios disponibles:

   | Servicio    | URL / Puerto              |
   |-------------|---------------------------|
   | Frontend    | http://localhost:3000     |
   | Backend     | http://localhost:8000     |
   | Mailer      | interno (`mailer:3000`)   |
   | Postgres    | interno (`postgres:5432`) |
   | Redis       | interno (`redis:6379`)    |

## Variables de entorno

Hay dos archivos:

- **`.env.dev`** — plantilla con valores de ejemplo. **Sí** se versiona en git.
  Sirve de referencia de qué variables se necesitan.
- **`.env`** — archivo real con tus secretos. **No** se versiona (está en `.gitignore`).
  Es el que lee `docker compose` automáticamente.

### Referencia de variables

| Variable                 | Descripción                                                        |
|--------------------------|---------------------------------------------------------------------|
| `POSTGRES_USER`          | Usuario de PostgreSQL                                               |
| `POSTGRES_PASSWORD`      | Contraseña de PostgreSQL                                            |
| `POSTGRES_DB`            | Nombre de la base de datos                                          |
| `POSTGRES_HOST`          | Host de la BD (dentro de Docker: `postgres`)                       |
| `POSTGRES_PORT`          | Puerto de la BD (por defecto `5432`)                                |
| `REDIS_PASSWORD`         | Contraseña de Redis (`--requirepass`)                               |
| `DJANGO_SECRET_KEY`      | Clave secreta de Django                                             |
| `DJANGO_DEBUG`           | `true` en desarrollo, `false` en producción                        |
| `DJANGO_ALLOWED_HOSTS`   | Hosts permitidos, separados por comas                              |
| `CORS_ALLOWED_ORIGINS`   | Orígenes permitidos por CORS en el backend, separados por comas    |
| `MAIL_MAILER`            | Driver de correo (informativo, actualmente solo `smtp`)            |
| `MAIL_HOST`              | Host SMTP (Brevo: `smtp-relay.brevo.com`)                          |
| `MAIL_PORT`              | Puerto SMTP (`587`)                                                 |
| `MAIL_USERNAME`          | Usuario/login SMTP                                                  |
| `MAIL_PASSWORD`          | SMTP key (Brevo → SMTP & API → SMTP, **no** es la password de la cuenta) |
| `MAIL_ENCRYPTION`        | `tls`                                                                |
| `MAIL_FROM_ADDRESS`      | Correo remitente por defecto                                        |
| `MAIL_FROM_NAME`         | Nombre remitente por defecto                                        |
| `MAILER_API_KEY`         | Clave compartida entre `backend`/`celery-worker` y el `mailer` (header `mailer-api-key`) |
| `MAIL_SERVICE_URL`       | URL interna del microservicio `mailer` (`http://mailer:3000/`)     |
| `ALLOWED_ORIGINS`        | Orígenes permitidos por CORS en el `mailer`, separados por comas   |
| `STRIPE_MODE`            | `test` o `live` — decide qué juego de claves de abajo usa el backend (default `test`) |
| `STRIPE_TEST_SECRET_KEY` | Clave secreta de Stripe, modo sandbox (`sk_test_...`)               |
| `STRIPE_TEST_PUBLISHABLE_KEY` | Clave publicable de Stripe, modo sandbox (`pk_test_...`)       |
| `STRIPE_TEST_WEBHOOK_SECRET`  | Secreto del webhook de Stripe, modo sandbox (`whsec_...`)      |
| `STRIPE_LIVE_SECRET_KEY` | Clave secreta de Stripe, modo producción — vacía hasta pasar a live |
| `STRIPE_LIVE_PUBLISHABLE_KEY` | Clave publicable de Stripe, modo producción                    |
| `STRIPE_LIVE_WEBHOOK_SECRET`  | Secreto del webhook de Stripe, modo producción                 |
| `STRIPE_CHECKOUT_SUCCESS_URL` | A dónde redirige Stripe tras un pago exitoso (URL del frontend, `{CHECKOUT_SESSION_ID}` lo reemplaza Stripe) |
| `STRIPE_CHECKOUT_CANCEL_URL`  | A dónde redirige Stripe si el usuario cancela el checkout          |
| `PLANE_BASE_URL`         | URL base de la instancia de Plane (`https://plane.dentarios.com.mx`) |
| `PLANE_WORKSPACE_SLUG`   | Slug del workspace de Plane                                         |
| `PLANE_PROJECT_ID`       | Id del proyecto de Plane donde se crean las alertas                 |
| `PLANE_API_KEY`          | API key de Plane (Workspace → Settings → API Tokens)                |
| `R2_ACCESS_KEY`          | Access Key ID del token de R2 (R2 → Administrar tokens de API de R2) |
| `R2_SECRET_KEY`          | Secret Access Key del token de R2                                   |
| `R2_BUCKET_NAME`         | Bucket **público** (`academy-r2`) — banners, thumbnails, avatares      |
| `R2_PRIVATE_BUCKET_NAME` | Bucket **privado**, sin dominio (`academy-r2-private`) — video/material de curso |
| `R2_ENDPOINT`            | Endpoint S3 de la cuenta: `https://<ACCOUNT_ID>.r2.cloudflarestorage.com` |
| `R2_PUBLIC_URL`          | Dominio personalizado conectado al bucket **público** (`https://media.dentarios.com.mx`) |

> **Nota sobre Redis:** el servidor arranca solo con contraseña (`--requirepass`),
> sin usuario ACL. Por eso las URLs de conexión usan el formato
> `redis://:${REDIS_PASSWORD}@redis:6379/N` (usuario vacío, `:` antes del password).
> Se usan tres bases lógicas: `/0` caché (incluye el rate limiting del backend),
> `/1` broker de Celery, `/2` resultados de Celery.

> **Nota sobre el correo:** el `backend` y `celery-worker` **no** envían correos
> directamente por SMTP. Le hacen `POST` al microservicio `mailer` (autenticado con
> el header `mailer-api-key`), que es quien habla SMTP con Brevo. Ver
> [`mailer/README.md`](./mailer/README.md) para el detalle de la API.

## Comandos útiles

```bash
# Levantar en segundo plano
docker compose up -d --build

# Ver logs
docker compose logs -f backend
docker compose logs -f mailer
docker compose logs -f celery-worker

# Ejecutar migraciones manualmente
docker compose exec backend python manage.py migrate

# Crear un superusuario
docker compose exec backend python manage.py createsuperuser

# Correr las pruebas del backend
docker compose exec backend python manage.py test users uploads courses payments observability

# Correr las pruebas del mailer
docker compose exec mailer npm test

# Detener y eliminar contenedores
docker compose down

# Detener y ELIMINAR también los volúmenes (borra la BD)
docker compose down -v
```

## API de autenticación (`backend`)

Todas las rutas están montadas bajo `/api/`.

| Método | Ruta                            | Descripción                                              | Auth |
|--------|----------------------------------|-----------------------------------------------------------|------|
| GET    | `/api/health/`                   | Healthcheck                                                | No   |
| POST   | `/api/auth/register/`            | Registro; crea el usuario sin verificar y envía un código | No   |
| POST   | `/api/auth/verify-email/`        | Verifica el correo con el código de 6 dígitos              | No   |
| POST   | `/api/auth/resend-code/`         | Reenvía el código de verificación                          | No   |
| POST   | `/api/auth/login/`               | Login (JWT); rechaza si el correo no está verificado, si la cuenta está bloqueada, o si ya hay 3 dispositivos activos. Dispara una alerta de seguridad por correo | No |
| POST   | `/api/auth/password-reset/`      | Solicita un código para restablecer la contraseña          | No   |
| POST   | `/api/auth/password-reset/confirm/` | Confirma el código y cambia la contraseña               | No   |
| GET    | `/api/auth/me/`                  | Perfil del usuario autenticado                             | JWT  |
| POST   | `/api/token/refresh/`            | Refresca el access token                                    | No   |
| POST   | `/api/token/blacklist/`          | Invalida un refresh token (logout)                          | No   |

Los endpoints de registro, login, verificación, reenvío de código y reset de
contraseña tienen **rate limiting por IP** (`ScopedRateThrottle`) para mitigar
fuerza bruta; ver `REST_FRAMEWORK.DEFAULT_THROTTLE_RATES` en
`backend/config/settings.py`.

**Control de acceso** (`users/access_control.py`, extiende el módulo 4 del
plan de arquitectura):

- **Límite de dispositivos**: cada cuenta puede tener como máximo
  `settings.MAX_DEVICES_PER_USER` (3) dispositivos con sesión activa. En
  cada login se calcula un fingerprint simple (`sha256(IP + user-agent)`) y
  se busca en `Device`: si ya existía, solo se actualiza `last_login`; si es
  nuevo y la cuenta ya tiene 3, el login se **rechaza** (400) pidiendo
  cerrar sesión en otro dispositivo — no se expulsa al más viejo en
  silencio. Corre bajo `select_for_update()` sobre la fila del usuario para
  que dos logins simultáneos desde dos dispositivos nuevos no se cuelen los
  dos a la vez. Staff puede ver y borrar dispositivos desde `/admin/`
  (`DeviceAdmin`) para liberarle un lugar a alguien.
- **Bloqueo manual de cuenta**: `User.is_blocked` (default `False`),
  activable solo desde `/admin/`. El login lo revisa antes que cualquier
  otra cosa y responde 400 con un mensaje explícito en vez de un error
  genérico de credenciales.

## Flujo de correo

1. **Registro** → se crea el usuario (`is_verified=False`) y se envía un código de
   6 dígitos vía `POST /mailer/code`.
2. **Verificación** → al validar el código, el usuario queda `is_verified=True` y
   se dispara (por Celery) un correo de bienvenida vía `POST /mailer/welcome`.
3. **Login** → si el usuario está verificado, se emite el JWT y se dispara (por
   Celery) una alerta de seguridad vía `POST /mailer/login-alert` con fecha, IP y
   user-agent.
4. **Reset de password** → reutiliza el mismo `POST /mailer/code` que la
   verificación de registro (no hay plantilla dedicada de "reset" en el mailer).

## Subida de archivos a R2 (`backend/uploads/`)

El panel de administración (`academy.dentarios.com.mx`) sube archivos **directo
al bucket R2** con URLs firmadas — el backend nunca recibe los bytes del
archivo, solo genera las URLs y valida *después* de que el archivo ya está en
R2 (borrándolo si no pasa la validación). Esto evita que subidas de video de
varios GB / horas de duración pasen por el servidor Django.

Restringido a usuarios `is_staff`. Rutas bajo `/api/uploads/`:

| Método | Ruta                  | Uso                                                              |
|--------|-----------------------|-------------------------------------------------------------------|
| POST   | `/presign/`            | Imagen: 1 URL `PUT`. Video: inicia un *multipart upload* y devuelve una URL por parte (100MB c/u). Acepta `visibility: "public"\|"private"`. |
| POST   | `/confirm/`            | Imagen: marca que el `PUT` terminó y encola la validación.        |
| POST   | `/complete/`           | Video: cierra el multipart upload (con los ETags de cada parte) y encola la validación. |
| POST   | `/abort/`              | Cancela una subida en curso (aborta el multipart o borra el objeto). |
| GET    | `/<id>/status/`         | Polling del resultado: `validating` → `confirmed` (+ `public_url` si es público) o `rejected` (+ `detail`). |
| GET    | `/<id>/playback-url/`   | Solo para archivos privados confirmados: genera una URL de lectura firmada de corta duración (`UPLOADS_PLAYBACK_URL_EXPIRES_IN`, 10 min por defecto). |

**Dos buckets, dos propósitos** (`visibility` en el request de `/presign/`):

| Bucket | Env var | Para qué | Cómo se sirve |
|---|---|---|---|
| Público (`academy-r2`) | `R2_BUCKET_NAME` | Banners, thumbnails, avatares | URL directa y permanente vía `R2_PUBLIC_URL` |
| Privado (`academy-r2-private`) | `R2_PRIVATE_BUCKET_NAME` | Video/material de curso protegido | Sin dominio ni acceso público — solo `/playback-url/`, con expiración corta |

El bucket privado no tiene dominio personalizado ni URL de desarrollo pública
habilitada — un objeto ahí es inalcanzable sin una URL firmada vigente, ni
siquiera conociendo la ruta exacta.

**Validación** (`uploads/validation.py`, corre en Celery — ver más abajo): tamaño real
vía `HEAD` a R2 (no lo que declaró el cliente), firma binaria de los primeros bytes
(no solo la extensión/`Content-Type`), y dimensiones/resolución.

| Tipo   | Formatos aceptados          | Tamaño máx. | Dimensiones máx. |
|--------|------------------------------|-------------|-------------------|
| Imagen | JPEG, PNG, WEBP              | 25 MB       | 1920×1080          |
| Video  | MP4                           | 30 GB       | 3840×2160 (4K), sin límite de duración |
| Documento | PDF                        | 50 MB       | — |

La resolución del video se valida con `ffprobe` apuntando a una URL legible —
la pública si el bucket es público, o una firmada temporal
(`UPLOADS_VALIDATION_URL_EXPIRES_IN`) si es privado — que solo lee los
metadatos necesarios (usa HTTP range requests), no descarga el archivo
completo. Por eso funciona igual de rápido para un video de 2 minutos que
para uno de varias horas, sea público o privado.

**Por qué usa Celery**: `ffprobe` sobre la red y las descargas de validación
pueden tardar varios segundos; correrlas dentro del request de `/complete/`
bloquearía un worker de Gunicorn. En cambio, `/confirm/` y `/complete/`
responden de inmediato con `status: "validating"` y encolan
`uploads.tasks.validate_upload_task`; el panel hace polling corto a
`/status/` (segundos, no los minutos que puede tardar la subida en sí, que
ocurre directo navegador → R2 sin pasar por el backend).

## Cursos (`backend/courses/`)

Catálogo, temario (módulos/lecciones), inscripción y progreso. El video de
cada lección vive en el bucket **privado** de `uploads` — se sirve con el
mismo mecanismo de URL firmada que `uploads.PlaybackUrlView`, pero exigiendo
estar inscrito en el curso en vez de ser staff.

| Método | Ruta                                          | Auth                          |
|--------|-------------------------------------------------|--------------------------------|
| GET    | `/api/courses/`                                  | Pública (borradores solo staff) |
| GET    | `/api/courses/categories/`                       | Pública                        |
| GET    | `/api/courses/<slug>/`                           | Pública (borradores solo staff) |
| GET    | `/api/courses/<slug>/lessons/<id>/video/`        | Inscrito en el curso (o staff) |
| POST   | `/api/courses/<slug>/lessons/<id>/complete/`     | Inscrito en el curso (o staff) |
| GET    | `/api/courses/<slug>/progress/`                  | Inscrito en el curso           |
| POST   | `/api/courses/enroll/`                           | `is_staff`                     |
| POST   | `/api/courses/materials/`                        | `is_staff`                     |
| GET    | `/api/courses/materials/<id>/download/`          | Inscrito en el curso (o staff) |

`POST /enroll/` inscribe manualmente a un usuario (`email` + `course_slug`) —
cubre el caso de "transferencia bancaria: el administrador activa el acceso"
del requisito #4, sin depender de que exista el módulo de pagos todavía.

**Categorías y nivel**: un curso puede tener varias categorías (`Category`,
ManyToMany — ej. "Google Ads" + "Marketing" al mismo tiempo) y un nivel único
(`level`: `beginner`/`advanced`/`expert`). `GET /api/courses/` acepta
`?category=<slug>` y `?level=<beginner|advanced|expert>` para filtrar el
catálogo; `GET /api/courses/categories/` lista todas las categorías (para
armar los filtros en el frontend). Las categorías se gestionan desde
`/admin/` — no requirió API propia de escritura, es infrecuente.

**Material de apoyo** (PDF u otro archivo, ej. una guía descargable): se sube
igual que cualquier otro archivo por `uploads` (`POST /api/uploads/presign/`
→ `PUT` → `/confirm/`), y una vez confirmado se anexa a un curso o a una
lección puntual con `POST /api/courses/materials/`
(`{upload_id, title, order, course_slug}` o `{..., lesson_id}` en vez de
`course_slug`). Cualquier usuario `is_staff` puede subir y anexar material,
no hace falta ser superusuario. La descarga respeta la visibilidad del
`Upload`: si es público, URL fija; si es privado, URL firmada de corta
duración — en ambos casos exige que el usuario esté inscrito en el curso.

La gestión de cursos/módulos/lecciones (crear la estructura, asignar el
video de cada lección) se hace hoy desde `/admin/` de Django — no hay panel
propio todavía. Subir y anexar material sí tiene API propia (arriba) porque
es la operación que se repite con más frecuencia.

**Sin N+1**: `CourseListView`/`CourseDetailView` usan `select_related` para
FKs (`thumbnail`, `video`) y `prefetch_related`/`Prefetch` para relaciones
múltiples (`categories`, `modules`, `lessons`, `materials`), y
`LessonSerializer.get_completed` lee un
`Prefetch(..., to_attr='user_progress')` ya filtrado al usuario en vez de
consultar por lección. El número de queries del catálogo y del detalle de
curso es constante sin importar cuántos módulos/lecciones/materiales
tenga — cubierto por `CourseListViewQueryCountTests`/
`CourseDetailViewQueryCountTests` (`assertNumQueries`) para que una
regresión futura rompa el test, no solo se note en producción.

## Pagos (`backend/payments/`)

Checkout con Stripe. Las claves de sandbox y de producción viven en
variables separadas (`STRIPE_TEST_*` / `STRIPE_LIVE_*`) y `STRIPE_MODE`
decide cuál juego usa el backend (`test` por defecto) — pasar a producción
es cambiar `STRIPE_MODE=live` con las `STRIPE_LIVE_*` ya llenas, sin pisar
ni perder las claves de sandbox.

| Método | Ruta                          | Auth       |
|--------|-------------------------------|------------|
| POST   | `/api/payments/checkout/`     | Autenticado |
| POST   | `/api/payments/webhook/`      | Firma de Stripe (sin JWT) |
| POST   | `/api/payments/manual-orders/`| `is_staff` |
| GET    | `/api/payments/analytics/`    | `is_staff` |

- `POST /checkout/` — `AllowAny` (no requiere JWT): recibe
  `{course_slug, modality}` (`modality` opcional, default `standard`) y,
  sin sesión iniciada, además `{guest_email, guest_name}`. Valida que el
  curso esté publicado, que ofrezca esa modalidad, que haya cupo (chequeo
  informativo, ver modalidades/cupos abajo) y — si no hay usuario
  autenticado — que el curso sea de un solo día (`Course.is_one_day_event`,
  ver checkout de invitado abajo) y que vengan los datos de invitado.
  Con usuario autenticado, también valida que no tenga ya una inscripción
  activa. Crea una Stripe Checkout Session y devuelve `{checkout_url}` para
  redirigir al frontend. Crea un `Order` en `pending` — el acceso **no** se
  activa aquí.
- `POST /webhook/` es el único punto que activa el acceso. Verifica el
  header `Stripe-Signature` contra `STRIPE_WEBHOOK_SECRET`
  (`stripe.Webhook.construct_event`) antes de procesar nada — sin firma
  válida, responde 400 y no toca la base de datos. Con
  `checkout.session.completed`: inscribe al usuario de forma atómica
  (`courses.enrollment_service.enroll_user`, ver modalidades/cupos abajo) y
  marca la `Order` como `paid`; si ya no había cupo, la deja en
  `needs_review` sin inscribir a nadie de más (ver abajo). Es idempotente
  ante reintentos de Stripe. Dispara `POST /mailer/sale-course` solo si la
  inscripción se completó.
- `GET /analytics/` — compras y revenue por curso **y por categoría** (solo
  `Order` en `paid`), ambos ordenados de más a menos vendido, para que el
  negocio vea qué cursos/categorías se están vendiendo mejor. Una compra
  suma en cada categoría del curso comprado.
- `POST /manual-orders/` — solo staff. Da de alta una compra pagada **fuera**
  de Stripe (depósito/transferencia bancaria): el caso típico son los
  seminarios presenciales, donde la persona deposita y después manda su
  nombre, correo y teléfono por su cuenta. Recibe
  `{course_slug, modality, email, name, phone?, amount?, send_email?}`
  (`amount` vacío = precio de lista de esa modalidad) y crea, en una sola
  transacción, una `Order` ya `paid` (`payment_method=manual`) y la
  `Enrollment` correspondiente — así la venta sí cuenta en
  `GET /analytics/`, cosa que el alta "solo inscripción" de abajo no hacía.
  **No** valida cupo: si ya depositó, se le registra sin importar si la
  modalidad ya está llena (`enroll_user(..., bypass_capacity=True)`).
  Siempre queda como invitado (`guest_email`/`guest_name`/`guest_phone`) —
  **nunca** se liga a una cuenta existente aunque el correo coincida, es
  solo el registro de que alguien pagó y sus datos de contacto, no un login.
- `POST /api/courses/enroll/` (`AdminEnrollView`, ver más abajo) sigue
  existiendo para el caso distinto de **otorgar acceso sin registrar un
  pago** (cortesías, correcciones manuales) a una cuenta que ya existe — sí
  valida cupo y no crea `Order`.

**Modalidades y cupos** (`courses/models.py`, `courses/enrollment_service.py`):
un curso siempre tiene la modalidad `standard` (grabado, sin límite de
cupo, precio en `Course.price`) y opcionalmente `presential`/`live`, cada
una con su propio precio (`presential_price`/`live_price`) y cupo
(`presential_capacity`/`live_capacity`) — un curso puede ser presencial y
en vivo a la vez, con precios distintos. `Enrollment`/`Order` guardan en
qué `modality` se inscribió/compró cada quien.

- **Condición de carrera resuelta**: si dos personas intentan tomar el
  último cupo casi al mismo tiempo, `enrollment_service.enroll_user` corre
  dentro de una transacción con `select_for_update()` sobre la fila del
  curso — la segunda transacción espera a que la primera termine y vuelve a
  contar los cupos ya actualizados antes de decidir, así que nunca se
  inscribe a más gente de la que hay lugar. Probado con un test real de
  concurrencia (dos hilos, dos conexiones de BD, `TransactionTestCase`) que
  lanza dos inscripciones simultáneas contra un cupo de 1 y verifica que
  solo una gane.
- Se usa en los tres lugares donde se crea una inscripción: `AdminEnrollView`
  (cortesía manual, valida cupo), el webhook de Stripe (automática al
  confirmarse el pago, valida cupo) y `payments.manual.register_manual_order`
  (alta manual de depósito, `bypass_capacity=True` — ver abajo).
- El checkout también valida cupo, pero de forma **informativa** (una
  consulta simple, sin lock) — evita que alguien empiece a pagar por algo
  obviamente agotado, pero el chequeo que realmente previene la sobreventa
  es el atómico de arriba, al confirmarse el pago.
- **Pago confirmado sin cupo** (dos compras casi simultáneas, ambas
  terminan pagando): la `Order` queda en `needs_review` (no se inscribe a
  nadie de más, no se manda el correo de venta) para que staff decida
  manualmente — reembolsar o abrir un cupo extra.

**Checkout de invitado** (`Course.is_one_day_event`): los talleres/eventos
de un solo día se pueden comprar **sin cuenta ni sesión iniciada** — el
resto de los cursos (acceso indefinido a contenido grabado) siguen
requiriendo cuenta, porque sin cuenta no habría cómo darle acceso al
temario después.

- `Enrollment.user`/`Order.user` son nulos en compras de invitado; en su
  lugar guardan `guest_email`/`guest_name`. Un `CheckConstraint` en ambos
  modelos exige que exista uno de los dos (usuario o correo de invitado) —
  no puede quedar una fila sin ninguna identidad.
- `enrollment_service.enroll_user(user, course, ...)` acepta `user=None` +
  `guest_email`/`guest_name` — el invitado cuenta contra el cupo exactamente
  igual que un usuario registrado (mismo `select_for_update`, misma
  protección contra sobreventa).
- `CheckoutSerializer` exige `guest_email`/`guest_name` cuando no hay sesión
  iniciada, y rechaza el checkout anónimo si el curso **no** es de un solo
  día ("Debes iniciar sesión para comprar este curso.").
- El correo de confirmación de compra (`sale-course`) se manda al
  `guest_email` cuando no hay usuario. Un invitado nunca obtiene acceso al
  panel (no tiene cuenta) — su "inscripción" es solo el registro de que
  pagó y ocupa un cupo del evento.

**Catálogo sincronizado con Stripe** (`payments/stripe_client.sync_course_to_stripe`):
cada `Course` guarda un `stripe_product_id` (un solo Product por curso) y,
por cada modalidad activa, su propio Price (`stripe_price_id`/
`stripe_presential_price_id`/`stripe_live_price_id`, cada uno con su
`stripe_synced_*_price` para saber si sigue vigente).
El checkout **nunca arma el monto a mano** (`price_data`) — siempre manda el
`price` id ya sincronizado, así el precio cobrado no puede desincronizarse
del que se muestra en el catálogo. La sincronización:
  - Se dispara automáticamente al guardar un curso desde `/admin/`
    (`CourseAdmin.save_model`) — si Stripe falla, el curso se guarda igual
    (con un aviso) y el checkout reintenta la sincronización después.
  - Es idempotente: si `stripe_synced_price` ya coincide con `course.price`,
    no llama a Stripe (evita generar un Price nuevo en cada intento de compra).
  - Ante un cambio de precio, crea un Price nuevo y archiva el anterior
    (`active=False`) — los Price de Stripe son inmutables, no se editan.
  - `create_checkout_session` corre esta sincronización justo antes de crear
    la sesión, como red de seguridad: aunque la sync del admin haya fallado
    o el curso se haya creado fuera del admin, nunca se cobra un precio viejo.
  - El tipo de cambio a otras monedas lo resuelve Stripe automáticamente
    (conversión de la red de la tarjeta / Adaptive Pricing); el precio base
    sincronizado siempre es en MXN.

## Observabilidad (`backend/observability/`)

Cuando algo requiere que una persona intervenga a mano (un pago confirmado
sin cupo, un correo de confirmación que falló) se crea automáticamente un
issue en **Plane** (el gestor de tareas open-source, tipo Jira, que usa el
equipo) — así queda como una tarea accionable en el tablero del equipo, no
solo una línea en un log que nadie ve.

- `observability/plane_client.py` — `create_issue(title, description_html,
  priority, state_id)` hace el `POST` a la API de Plane
  (`/api/v1/workspaces/<workspace>/projects/<project>/issues/`, header
  `X-API-KEY`). `PLANE_BASE_URL`/`PLANE_WORKSPACE_SLUG`/`PLANE_PROJECT_ID`/
  `PLANE_API_KEY` (credenciales, sí cambian por entorno) viven en `.env`;
  `DEFAULT_STATE_ID` (la columna del proyecto de alertas donde caen todos
  los issues) y `priority` van hardcodeados en el código — no son
  credenciales ni cambian por entorno, así que no tiene sentido pasarlos
  por variable de entorno.
- `observability/tasks.py` — `create_plane_issue_task` corre la llamada a
  Plane en Celery (async: un `POST` a un servicio externo no debe bloquear
  ni arriesgar el webhook de pago que lo dispara) y **nunca relanza** — si
  Plane está caído o mal configurado, se loguea y ya. Si `PLANE_API_KEY`
  está vacía, no intenta llamar a Plane (útil en desarrollo sin credenciales).
- `observability/alerts.py` — funciones semánticas de alto nivel que arman
  el título/descripción de cada tipo de alerta:
  - `notify_order_needs_review(order)` — pago confirmado pero ya sin cupo
    (prioridad `urgent`), disparada desde `StripeWebhookView` cuando
    `enroll_user` lanza `SoldOutError` (ver modalidades y cupos arriba).
  - `notify_sale_email_failed(order, error)` — la compra se procesó pero
    el correo de confirmación falló al enviarse (prioridad `medium`).
- Nuevos tipos de alerta se agregan igual: una función en `alerts.py` que
  arma el mensaje y llama a `create_plane_issue_task.delay(...)`.

## Pruebas

- **Backend**: `backend/users/tests/` — pruebas unitarias (modelos, cliente del
  mailer, tareas de Celery) y una prueba **end-to-end** que recorre el flujo
  completo registro → verificación → login → perfil, y reset de password → login.
  Todas las llamadas salientes al mailer van mockeadas.
  `backend/uploads/tests/` cubre las vistas (presign/confirm/complete/abort/status),
  la tarea de Celery y `validation.py` (firmas de archivo, dimensiones con Pillow,
  parseo de `ffprobe`), todo mockeando R2/`subprocess`/`requests` — no requiere
  credenciales reales para correr.
  `backend/courses/tests/` cubre el catálogo (incluye filtros por categoría/
  nivel), la inscripción, el gate de video/material por inscripción, el
  progreso, anexar material (PDF), el número de queries del catálogo/
  detalle de curso (`assertNumQueries`, ver nota de N+1 arriba), la
  validación de precios no negativos, y `enroll_user`/cupos — incluye una
  prueba real de concurrencia con dos hilos (`TransactionTestCase`) contra
  un cupo de 1, para probar que la condición de carrera queda resuelta de
  verdad y no solo "en teoría".
  `backend/payments/tests/` cubre el checkout (con y sin modalidad,
  mockeando la llamada a Stripe), el webhook (con un payload firmado de
  verdad, HMAC-SHA256, no un mock de la librería — prueba la verificación
  de firma real, incluyendo firma inválida, ausencia del header, y el caso
  de pago confirmado sin cupo), la sincronización con Stripe, y la
  analítica de ventas por curso y por categoría.
  `backend/observability/tests/` cubre el cliente de Plane (headers/URL/
  payload), la tarea de Celery (no relanza si Plane falla, no llama si no
  hay API key) y que cada alerta arme el título/prioridad correctos.
- **Mailer**: `mailer/test/` — schemas de Zod, middlewares (auth/validación) y
  rutas HTTP con Supertest, mockeando `nodemailer`.

## CI/CD

`.github/workflows/ci.yml` corre en cada push/PR a `main` y `dev`, con dos jobs en
paralelo:

- **`backend-tests`**: levanta Postgres y Redis como *service containers*, corre
  migraciones y `manage.py test users uploads courses payments observability`.
- **`mailer-tests`**: `npm ci`, `npm test`, `npm run build`.

## Estructura del proyecto

```
.
├── backend/          # Django REST Framework
│   ├── users/         # Registro, login, verificación por correo, reset de password
│   ├── uploads/       # Subida a R2: presign, multipart, validación (Celery)
│   ├── courses/       # Catálogo, temario, categorías/nivel, modalidades/cupos, inscripción, progreso
│   ├── payments/      # Checkout Stripe, webhook, analítica de ventas
│   └── observability/ # Alertas operativas -> issues en Plane
├── mailer/           # Microservicio de correo (Express + TypeScript + Zod)
├── frontend/         # Next.js
├── .github/
│   └── workflows/    # CI (GitHub Actions)
├── compose.yml       # Definición de servicios
├── .env.dev          # Plantilla de variables (versionada)
├── .env              # Variables reales (NO versionada)
└── .gitignore
```
