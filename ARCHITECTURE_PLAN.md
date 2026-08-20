# Plan de módulos — Academy by Dentarios

Este documento traduce `requirements.md` (los requerimientos funcionales del
cliente) en módulos de código y un orden de construcción. Es un documento
vivo: se actualiza según avanza el proyecto, a diferencia de `requirements.md`
que es la fuente de verdad de lo que pidió el cliente. Para el detalle
endpoint por endpoint (rutas, auth, headers, query params, bodies) ver
`API_DOCUMENTATION.md`.

## Estado actual (ya construido)

| App/servicio | Cubre |
|---|---|
| `backend/users/` | Registro, login (JWT), verificación de email, reset de password, alerta de login, límite de 3 dispositivos por cuenta, bloqueo manual de cuenta |
| `backend/uploads/` | Subida directa a R2 (imágenes/video/documentos), validación post-subida (firma de archivo, dimensiones, `ffprobe`), bucket público + **bucket privado con URLs firmadas de lectura** (ver más abajo) |
| `backend/courses/` | Catálogo, temario (módulos/lecciones), video de lección vía URL firmada o **HLS adaptativo (360p–1080p)**, inscripción manual, progreso, borrado suave |
| `backend/payments/` | Checkout con Stripe (modo sandbox/live), webhook con verificación de firma, modalidades/cupos con inscripción atómica, correo de venta, analítica de compras por curso/categoría |
| `backend/observability/` | Alertas operativas → issues en Plane (pago sin cupo, correo de venta fallido) |
| `backend/live_sessions/` | Recordatorio de sesión en vivo vía Celery Beat, localizado al huso horario de cada inscrito (`User.timezone`) — ver punto 6 |
| `backend/audit/` | Tabla `audit_log` + trigger de Postgres: quién y qué cambió en `users_user`/`courses_course` (alta, baja, cambios, cambio de password) |
| `mailer/` | Envío transaccional de correo (Brevo), plantillas: `welcome`, `code`, `login-alert`, `sale-course`, `presential-course`, `collaboration`, `live-session-reminder`, `access-granted`, `course-updated`, `access-expiring` |
| Infra | Postgres, Redis, Celery worker, **Celery Beat**, CI con tests obligatorios |

## Corrección de arquitectura: video protegido (requisito #8) — ✅ implementado

**Problema**: el bucket `academy-r2` con dominio personalizado hace público
**todo su contenido**, sin importar la carpeta — no hay forma de tener un
video "semi-público" ahí. Eso contradice el requisito de que los videos no se
puedan compartir/descargar libremente.

**Solución**: dos buckets con roles distintos.

| Bucket | Acceso | Para qué | Cómo se sirve |
|---|---|---|---|
| `academy-r2` (existente) | Público (dominio `media.dentarios.com.mx`) | Banners, thumbnails de curso, avatares — cosas que no importa que sean públicas y necesitan cargar rápido sin fricción (páginas de marketing, SEO) | URL directa, permanente |
| `academy-r2-private` (nuevo) | Privado, sin dominio ni URL pública | Video de lecciones, materiales descargables de curso | El backend genera una **URL firmada de lectura con expiración corta** (minutos) cada vez que un alumno inscrito la pide. Nunca hay una URL fija y pública para un video de curso. |

**Implementado en `uploads/`** (reutilizable, sin depender de que exista el
módulo de cursos todavía), probado extremo a extremo contra R2 real:

- `PresignedUploadRequestSerializer` acepta `visibility`: `public` (default,
  va a `academy-r2`) o `private` (va a `academy-r2-private`).
- `Upload` guarda en qué bucket quedó cada archivo (`bucket`, `visibility`).
- `uploads/validation.py` lee el archivo para validarlo (dimensiones/`ffprobe`)
  desde una URL firmada temporal cuando el bucket es privado, en vez de la
  URL pública — la validación nunca depende de que el archivo sea público.
- Endpoint `GET /api/uploads/<id>/playback-url/` — genera una URL de lectura
  firmada (expira en `UPLOADS_PLAYBACK_URL_EXPIRES_IN`, 10 min por defecto)
  para archivos del bucket privado. Hoy restringido a `is_staff` (como todo
  `uploads`); cuando exista el módulo de cursos, este mismo mecanismo se
  reutiliza pero con el permiso cambiado a "usuario inscrito en el curso de
  esa lección".
- Verificado con un video real: `PUT` multipart al bucket privado → `ffprobe`
  lo valida vía URL firmada → `playback-url` sirve el archivo (200) →  la
  misma URL sin firma responde 400 (confirmando que el bucket es realmente
  inaccesible sin firma, no solo "sin listar").

## Módulos que faltan y orden de construcción

El orden respeta dependencias reales (no se puede vender un curso que no
existe, no se puede recordar una mentoría que no se puede agendar, etc.) y
prioriza lo que genera ingreso antes que lo "nice to have".

### 1. `courses` — catálogo y estructura de curso — ✅ implementado
**Bloquea**: todo lo demás (pagos, acceso, comunicaciones de curso).

- Modelos: `Course`, `Module`, `Lesson` (video vía `uploads` bucket privado +
  `Upload`), `Material` (descargable, público o privado según el caso),
  `Enrollment` (usuario ↔ curso, con estado: activo/expirado), `LessonProgress`.
- API: `GET /api/courses/` (catálogo, filtra borradores salvo staff),
  `GET /api/courses/<slug>/` (temario completo + `is_enrolled`),
  `GET /.../lessons/<id>/video/` (URL firmada, requiere inscripción activa —
  reutiliza `r2_client.generate_presigned_get` con permiso distinto al de
  `uploads.PlaybackUrlView`, tal como estaba planeado),
  `POST /.../lessons/<id>/complete/` y `GET /.../progress/` (% de avance),
  `POST /api/courses/enroll/` (admin inscribe manualmente — cubre el caso de
  transferencia bancaria del requisito #4, antes de que exista `payments`).
- Django admin registrado (`CourseAdmin` con inlines de `Module`/`Lesson`)
  como herramienta de gestión de contenido mientras no exista un panel propio.
- Admin puede reemplazar un video o material sin recrear el curso (edición
  in-place de `Lesson`/`Material`, no versión nueva del curso completo) —
  responde directo al requisito de "actualizar cada 6 meses sin rehacer todo".
- Los 3 cursos iniciales (Facebook/Instagram/Google Ads) son **datos**, no
  código — se cargan una vez que el módulo existe.
- Probado extremo a extremo vía HTTP real: catálogo → 403 al pedir el video
  sin inscripción → admin inscribe → 200 con URL firmada real → progreso 100%.
- Precio: campo simple en MXN por ahora; multi-moneda queda para el punto 3.
- Material de apoyo (PDFs): `uploads` ahora acepta `application/pdf` como
  tercer tipo de archivo (`Upload.KIND_DOCUMENT`, valida tamaño ≤50MB y firma
  `%PDF-`). `POST /api/courses/materials/` anexa un Upload confirmado a un
  curso/lección con título y orden — cualquier `is_staff` puede usarlo, no
  solo superusuarios. La descarga (`GET /materials/<id>/download/`) respeta
  la visibilidad del archivo (pública o firmada) y exige inscripción, mismo
  patrón que el video de lección. Probado extremo a extremo con un PDF real.
- **Video con calidad adaptativa (HLS)** — ✅ implementado:
  - `Upload.hls_status` (`not_applicable`/`pending`/`processing`/`ready`/
    `failed`): tras confirmarse un video (`uploads.tasks.
    validate_upload_task`), se encola `transcode_video_task`, que corre
    `uploads.hls.transcode_to_hls` — ffmpeg (ya instalado en la imagen de
    `backend`/`celery-worker`, se usaba para `ffprobe`) genera variantes
    **360p/480p/720p/1080p** (se omiten las que excedan la resolución
    original — nunca se sube de escala) y las sube a `hls/<upload.id>/`
    en el mismo bucket privado, junto con el manifest `master.m3u8`.
  - **Servido por proxy de Django**, no por URL firmada directa (una URL
    firmada es por objeto — un manifest + decenas de segmentos no caben en
    ese modelo): `GET /.../lessons/<id>/hls/<subpath>`
    (`courses.views.LessonHLSView`). La primera petición (`master.m3u8`)
    exige JWT + estar inscrito, igual que el resto de la API, y devuelve
    el manifest reescrito con un **token de reproducción firmado**
    (`courses.hls_tokens`, `django.core.signing`, expira en
    `HLS_TOKEN_EXPIRES_IN` = 4h) anexado a cada línea. Las peticiones
    siguientes (sub-playlists/segmentos, que el reproductor dispara solo
    al resolver URLs relativas) se autentican con ese token en la query
    string en vez de JWT — necesario porque ni hls.js reenvía el header
    Authorization en cada request, ni Safari (HLS nativo) soporta headers
    custom en absoluto.
  - `GET /.../lessons/<id>/video/` ahora también devuelve `hls_master_url`
    cuando `hls_status=ready`, para que el frontend prefiera la versión
    adaptativa sobre `playback_url` (el archivo único de siempre).
  - Decisión de arquitectura confirmada con el cliente: HLS adaptativo
    (no varios MP4 fijos) servido por proxy de Django (no un Cloudflare
    Worker aparte) — más simple de arrancar, reutiliza el permiso "estar
    inscrito" que ya existe; migrar a un Worker queda como optimización
    futura si el volumen de video lo justifica.
- Categorías (`Category`: nombre + slug, ej. "Marketing", "Google Ads",
  "Facebook Ads", "TikTok Ads") y nivel (`Course.level`:
  `beginner`/`advanced`/`expert`). Un curso puede tener varias categorías
  (ManyToMany) pero un solo nivel. `GET /api/courses/` filtra con
  `?category=<slug>` y `?level=<...>`, validados por `CourseFilterSerializer`
  (400 claro si `level` no es uno de los choices o `category` no tiene forma
  de slug, en vez de filtrar en silencio a un catálogo vacío);
  `GET /api/courses/categories/` lista el catálogo de categorías para el
  frontend. Se gestionan desde `/admin/` (`CategoryAdmin`, `filter_horizontal`
  en `CourseAdmin`) — no se justificó API propia de escritura por ahora.
- **Validación de entrada**: cada endpoint que recibe body/query params pasa
  por un serializer de DRF (`is_valid(raise_exception=True)`) — es el
  equivalente a un middleware de validación tipo Zod, pero por endpoint en
  vez de global (el patrón idiomático de DRF). Auditado en agosto/2026: el
  único hueco era `CourseFilterSerializer` de arriba; el resto ya estaba
  cubierto. La única excepción intencional es `StripeWebhookView`, que lee
  `request.body` crudo porque valida la firma HMAC de Stripe sobre esos
  bytes exactos — meterle un serializer rompería esa verificación.
- Auditoría de N+1: `CourseListView`/`CourseDetailView` usan
  `select_related` (`thumbnail`, `video`) y `prefetch_related`/`Prefetch`
  (`categories`, `modules`, `lessons`, `materials`); `LessonSerializer.get_completed`
  lee un `Prefetch('progress_entries', ..., to_attr='user_progress')` ya
  filtrado al usuario en vez de una query por lección. El número de queries
  del catálogo/detalle es constante sin importar el tamaño del temario —
  fijado con `assertNumQueries` (`CourseListViewQueryCountTests`/
  `CourseDetailViewQueryCountTests`) para que una futura regresión rompa el
  test. Se aplicó el mismo criterio (`list_select_related`) a los admin de
  `courses`, `payments`, `uploads` y `users` con columnas FK.
- **Modalidades y cupos** (`MODALITY_STANDARD`/`PRESENTIAL`/`LIVE` en
  `courses/models.py`): un curso siempre tiene la modalidad `standard`
  (grabado, sin límite de cupo, `Course.price`) y opcionalmente
  `is_presential`/`is_live`, cada una con su propio precio
  (`presential_price`/`live_price`) y cupo obligatorio
  (`presential_capacity`/`live_capacity`, validados en `Course.clean()`) —
  un curso puede ser presencial y en vivo a la vez, con precios distintos.
  `Enrollment.modality`/`Order.modality` registran en qué modalidad se
  inscribió/compró cada quien.
- **Precios no negativos**: `price`/`presential_price`/`live_price` tienen
  `MinValueValidator(0)` (nivel formulario/serializer, vía `full_clean`) y
  además un `CheckConstraint` a nivel de base de datos — red de seguridad
  si algo llega a saltarse `full_clean` (script, migración de datos).
- **Condición de carrera en cupos, resuelta** (`courses/enrollment_service.py`,
  función `enroll_user`): corre dentro de una transacción con
  `select_for_update()` sobre la fila del curso, así que dos intentos
  concurrentes de tomar el último cupo quedan serializados — el segundo
  espera a que el primero termine y vuelve a contar los cupos actualizados
  antes de decidir. Se usa en los dos puntos donde se crea una inscripción:
  `AdminEnrollView` y el webhook de Stripe. Probado con un test real de
  concurrencia (dos hilos, dos conexiones de BD, `TransactionTestCase`) que
  lanza dos inscripciones simultáneas contra un cupo de 1 y confirma que
  solo una gana. El checkout también valida cupo, pero de forma
  informativa (sin lock, solo para no dejar arrancar un pago obviamente
  agotado) — el chequeo que realmente previene la sobreventa es el atómico
  de `enroll_user`, al confirmarse el pago.
- **Pago confirmado sin cupo** (ambas compras de una carrera por el último
  lugar llegan a pagarse): la `Order` queda en `Order.STATUS_NEEDS_REVIEW`
  (no se inscribe a nadie de más, no se manda correo de venta) — decisión
  explícita del cliente: revisión manual del staff (reembolso o cupo
  extra) en vez de reembolso automático.
- **Checkout sin cuenta para eventos de un solo día** (`Course.is_one_day_event`):
  corrige un error de lógica de negocio — el resto de los cursos (acceso
  indefinido a contenido grabado) sí necesitan cuenta para poder darle
  acceso al temario después, pero un taller/evento de un día no tiene ese
  problema, así que exigir cuenta ahí era una fricción innecesaria.
  `Enrollment.user`/`Order.user` son nulos en compras de invitado
  (`guest_email`/`guest_name` en su lugar; `CheckConstraint` en ambos
  modelos exige que exista uno de los dos). `enrollment_service.enroll_user`
  acepta `user=None` + datos de invitado y lo cuenta contra el cupo con la
  misma protección atómica que a un usuario registrado — no es un camino
  paralelo con menos garantías. `payments.views.CheckoutView` pasó de
  `IsAuthenticated` a `AllowAny`; es `CheckoutSerializer` quien exige cuenta
  (y rechaza con 400, no 401) salvo que el curso sea de un solo día, en
  cuyo caso exige `guest_email`/`guest_name` en su lugar.
- **Borrado de curso, dos niveles distintos**:
  - **Borrado suave** (`DELETE /api/courses/<slug>/`, solo staff —
    `permissions.IsAdminUser`, ver `CourseDetailView.delete`): pone
    `Course.deleted_at` y ya — nunca borra la fila ni las `Enrollment`/
    `Order` que la referencian. Un curso borrado desaparece del catálogo,
    del detalle, y ya no se puede comprar/inscribir gente nueva
    (`deleted_at__isnull=True` agregado a `CourseListView`,
    `CourseDetailView`, `CheckoutSerializer`, `ManualOrderSerializer`,
    `AdminEnrollSerializer`, `MaterialCreateSerializer`). Es la forma
    recomendada de "borrar" un curso desde ahora.
  - **Borrado real** (solo desde `/admin/`, `CourseAdmin`): sigue
    existiendo para limpiar cursos de prueba/basura, pero
    `has_delete_permission` lo **bloquea si el curso tiene inscripciones
    activas** — evita que `on_delete=CASCADE` destruya para siempre el
    historial de alumnos que sí pagaron/se inscribieron.
  - **Se archiva en Stripe al borrar** (`payments.stripe_client.
    archive_course_in_stripe`, llamado desde `CourseDetailView.delete`):
    desactiva el Product y todos los Price del curso — sin esto, un link
    de checkout ya generado (compartido, en un carrito abandonado) le
    seguiría cobrando a alguien un curso que ya no existe. Si Stripe falla,
    el borrado suave se queda igual (solo se loguea) — el curso no puede
    quedar "medio borrado" esperando a Stripe.
  - **Slug reutilizable tras borrar**: `Course.slug` dejó de ser
    `unique=True` a secas — ahora es un `UniqueConstraint(condition=
    Q(deleted_at__isnull=True))`, único solo entre cursos no borrados. Sin
    esto, borrar "curso-google-ads" habría inutilizado ese slug para
    siempre (el registro borrado nunca desaparece de la tabla).

### 2. `payments` — cobro y activación de acceso — ✅ implementado (Stripe modo sandbox)
**Depende de**: `courses` (necesita algo que vender).
**Desbloquea**: multi-moneda, cupones, comunicaciones de pago.

- `Order` (usuario o invitado, curso, **modalidad**, monto, moneda, estado
  `pending`/`paid`/`failed`/`needs_review`, `payment_method`
  `card`/`manual`, `stripe_checkout_session_id` único —sintético
  (`manual_<uuid>`) en las altas manuales—, `stripe_payment_intent_id`,
  `paid_at`). Se crea en `pending` al abrir el checkout — **nunca** se marca
  como pagada desde el propio endpoint de checkout, solo el webhook la mueve
  a `paid` (o `needs_review`, ver cupos en el punto 1); el alta manual de
  depósito (ver abajo) la crea directamente en `paid`.
- `POST /api/payments/checkout/` — recibe `{course_slug, modality}`, valida
  que el curso esté publicado, que ofrezca esa modalidad y tenga cupo
  (chequeo informativo, no atómico), y que el usuario no tenga ya una
  inscripción activa; crea una Stripe Checkout Session (`mode=payment`,
  `line_items` con el `price` id de esa modalidad ya sincronizado — ver
  catálogo sincronizado más abajo, nunca arma el monto en el momento) y
  devuelve `checkout_url` para redirigir al frontend.
- `POST /api/payments/webhook/` — sin autenticación JWT (Stripe no manda un
  token nuestro); la única validación es la **firma HMAC** del header
  `Stripe-Signature` contra `STRIPE_WEBHOOK_SECRET`
  (`stripe.Webhook.construct_event`), verificada con un payload firmado de
  verdad en los tests (no un mock de la librería) — sin esto, cualquiera
  podría simular un `checkout.session.completed` y obtener acceso gratis.
  En `checkout.session.completed`: inscribe al usuario de forma atómica
  (`courses.enrollment_service.enroll_user`) y marca la `Order` como
  `paid`; si el cupo ya se agotó, la deja en `needs_review` sin inscribir
  a nadie de más ni mandar el correo de venta. Es idempotente — un evento
  reenviado por Stripe no duplica la inscripción ni reenvía el correo.
  También maneja `checkout.session.expired` y `async_payment_failed`
  marcando la orden como `failed`. Si el curso se borró (borrado suave)
  **después** de abrirse el checkout pero **antes** de confirmarse el pago
  (ventana de carrera: alguien tenía la sesión de Stripe abierta cuando
  staff borró el curso), tampoco inscribe a nadie — la orden queda en
  `needs_review` igual que el caso de sobreventa, con su propia alerta.
- `GET /api/payments/analytics/` — solo staff. Cuenta de compras y revenue
  por curso (solo órdenes `paid`), **y también por categoría** (`courses`
  del punto 1: Category), ambos desgloses ordenados de más a menos vendido
  — más totales globales. Una compra suma en cada categoría del curso
  comprado (un curso con dos categorías no reparte la venta entre ellas,
  suma en ambas). Es el "análisis de cursos" que pidió el cliente para ver
  qué categorías/cursos venden más.
- Claves de Stripe: `STRIPE_TEST_SECRET_KEY`/`STRIPE_TEST_PUBLISHABLE_KEY`/
  `STRIPE_TEST_WEBHOOK_SECRET` (sandbox) y `STRIPE_LIVE_*` (producción, vacías
  por ahora) conviven en el mismo `.env`; `STRIPE_MODE` (`test` por defecto)
  decide cuál juego resuelve `settings.py` a `STRIPE_SECRET_KEY` etc. Pasar a
  producción es solo `STRIPE_MODE=live` con las `STRIPE_LIVE_*` llenas — no
  hace falta pisar/perder las claves de sandbox ni tocar código.
- El webhook lee la firma sobre `request.body` (bytes crudos), con
  `parser_classes = ()` en `StripeWebhookView` para garantizar que DRF nunca
  parsea el payload a JSON antes de validarlo — cualquier re-serialización
  (orden de llaves, espacios) rompería la verificación HMAC contra Stripe.
- **Catálogo sincronizado con Stripe** (`stripe_client.sync_course_to_stripe`):
  `Course` guarda un `stripe_product_id` (un Product por curso) y, por cada
  modalidad activa, su propio Price (`stripe_price_id`/
  `stripe_presential_price_id`/`stripe_live_price_id`, cada uno con su
  `stripe_synced_*_price`). El checkout manda solo el `price` id de la
  modalidad comprada — nunca vuelve a calcular el monto —
  así el precio cobrado no puede desincronizarse del que se ve en el
  catálogo. Se dispara automáticamente al guardar un curso desde `/admin/`
  (`CourseAdmin.save_model`; si Stripe falla, el curso se guarda igual con
  un aviso) y otra vez, como red de seguridad, justo antes de crear la
  sesión de checkout. Es idempotente (compara `stripe_synced_price` contra
  `course.price` en Python, sin pegarle a Stripe si no cambió nada) y, ante
  un cambio de precio, crea un Price nuevo y archiva el anterior en vez de
  editarlo (los Price de Stripe son inmutables). La conversión a otras
  monedas la resuelve Stripe automáticamente (Adaptive Pricing/red de la
  tarjeta) — el precio base sincronizado siempre es en MXN.
- **Alta manual de depósito/transferencia** (`POST /api/payments/manual-orders/`,
  solo staff): corrige un hueco del flujo anterior — los seminarios
  presenciales se cobran seguido por depósito bancario y la persona manda
  sus datos (nombre, correo, teléfono) después, sin necesariamente tener
  cuenta. `payments.manual.register_manual_order` crea, en una sola
  transacción, la `Order` ya `paid` (`payment_method=manual`) **y** la
  `Enrollment`, así la venta sí aparece en `GET /analytics/` (el viejo
  `AdminEnrollView` solo inscribía, sin registrar el pago). Siempre queda
  como invitado (`guest_email`/`guest_name`/`guest_phone`, campo nuevo en
  `Order` y `Enrollment`) — **nunca** se liga a una cuenta existente aunque
  el correo coincida, es puramente el registro de la compra y sus datos de
  contacto, no un alta de sesión. Llama a
  `enroll_user(..., bypass_capacity=True)`: como ya se pagó, el alta no se
  bloquea por falta de cupo — a diferencia del checkout normal y de
  `AdminEnrollView`, que sí lo respetan.
- `POST /api/courses/enroll/` (`AdminEnrollView`) se mantiene para el caso
  distinto de otorgar acceso **sin** pago (cortesías) a una cuenta
  existente — sigue validando cupo y no crea `Order`.
- Pendiente (no pedido todavía): cupones/promociones (`Coupon`), PayPal /
  Stripe Payment Links.

### `observability` — alertas operativas → Plane — ✅ implementado
**Depende de**: nada (infraestructura transversal, sin modelos propios).
**La usan hoy**: `payments`. Pensada para que cualquier módulo futuro
(`mentorships`, `live-sessions`) dispare sus propias alertas sin duplicar
la integración con Plane.

- La empresa usa **Plane** (gestor de tareas open-source tipo Jira) para
  seguimiento de trabajo. Cuando algo requiere intervención manual (no un
  error de programación, sino una decisión de negocio: reembolsar, abrir
  un cupo extra, revisar un correo que no llegó), se crea un issue ahí
  automáticamente en vez de que la única señal sea una línea de log que
  nadie revisa.
- `observability/plane_client.py` — `create_issue(title, description_html,
  priority, state_id)`, un `POST` directo a la API REST de Plane
  (`/api/v1/workspaces/<slug>/projects/<id>/issues/`, autenticado con
  header `X-API-KEY`). Las credenciales (`PLANE_BASE_URL`/
  `PLANE_WORKSPACE_SLUG`/`PLANE_PROJECT_ID`/`PLANE_API_KEY`) viven en
  `.env` porque cambian por entorno; `DEFAULT_STATE_ID` (columna del
  proyecto de alertas donde caen todos los issues) va hardcodeado en el
  cliente — no es una credencial ni cambia por entorno, así que no tiene
  sentido pasarlo por `.env`. Lo variable por alerta (título, descripción,
  prioridad) lo arma el código en `alerts.py`.
- `observability/tasks.py` — `create_plane_issue_task` (Celery): la llamada
  HTTP a Plane corre async y **nunca relanza** — un Plane caído o mal
  configurado no debe bloquear ni romper el flujo (ej. el webhook de pago)
  que disparó la alerta. Si `PLANE_API_KEY` está vacía, no intenta llamar
  (permite correr en desarrollo sin credenciales de Plane).
- `observability/alerts.py` — funciones semánticas por tipo de alerta
  (hoy: `notify_order_needs_review` — pago sin cupo, prioridad `urgent`;
  `notify_sale_email_failed` — falló el correo de confirmación, prioridad
  `medium`), ambas conectadas desde `payments.views.StripeWebhookView`.
  Agregar una alerta nueva es agregar una función aquí, no tocar el cliente
  ni la tarea de Celery.

### `audit` — bitácora de cambios (usuarios y cursos) — ✅ implementado
**Depende de**: nada nuevo (Postgres puro).

- **Trigger real de Postgres**, no algo que dispare Django: la migración
  inicial (`audit/migrations/0001_initial.py`, vía `RunSQL`) crea una
  función `audit_log_trigger()` en `plpgsql` y dos `CREATE TRIGGER`
  (`users_user_audit` sobre `users_user`, `courses_course_audit` sobre
  `courses_course`), registrados por Postgres en su catálogo interno
  `pg_trigger` — corren a nivel de base de datos en cada
  INSERT/UPDATE/DELETE, incluso si algo tocara la tabla por fuera de Django.
- Cada cambio cae en la tabla `audit_log` (modelo `audit.AuditLog`,
  `managed = False` — la tabla la crea y la llena el trigger, Django solo
  la lee): `table_name`, `operation`, `row_id`, `changed_by_id`,
  `new_data`/`old_data` (el row completo en JSON, antes/después),
  `metadata`, `changed_at`. Sin FK real hacia `users_user` a propósito: el
  trigger no debe poder fallar por una violación de constraint, y una fila
  de auditoría debe sobrevivir aunque se borre la cuenta que hizo el
  cambio.
- **Password nunca se guarda**, ni el hash: en `users_user` el trigger
  quita la llave `password` de `new_data`/`old_data` y, si cambió, deja
  `metadata: {"password_changed": true}` en su lugar — cubre el
  requerimiento de "auditar cambio de password" sin exponer nada
  reutilizable.
- **Quién lo hizo**: `changed_by_id` sale de la variable de sesión de
  Postgres `audit.user_id`, que pone `audit.middleware.AuditActorMiddleware`
  en cada request. JWT no usa sesión de Django, así que el
  `AuthenticationMiddleware` normal no resuelve el usuario real a tiempo
  para un middleware — este decodifica el JWT por su cuenta (barato, con
  `try/except` que nunca bloquea el request si el token es inválido; la
  autenticación real de la vista corre igual después, sin depender de
  esto). Fuera de un request (shell, script, Celery, migración de datos)
  `changed_by_id` queda `NULL` — es correcto, no hay quién.
- **Costo cero en tráfico anónimo**: si no hay JWT que resolver, el
  middleware no toca la base (0 queries extra) — importa porque el
  catálogo público es el endpoint de más volumen. Solo los requests
  autenticados pagan las 2 queries de `set_config` (una al entrar, otra al
  limpiar en el `finally`), y ese `finally` es justamente lo que garantiza
  que una conexión reutilizada nunca arrastre el actor del request
  anterior. Los tests de conteo de queries del catálogo
  (`CourseListViewQueryCountTests`/`CourseDetailViewQueryCountTests`)
  siguen fijando los mismos números que antes de la auditoría.
- Solo lectura desde `/admin/` (`AuditLogAdmin`): sin agregar/editar/borrar,
  para que sea de verdad un registro inmutable de lo que pasó.
- Probado extremo a extremo contra Postgres real (no mocks): creación,
  actualización y borrado de un curso y un usuario, confirmando en
  `pg_trigger` que los triggers existen y disparan, y que el password
  jamás aparece en `audit_log`.
- Alcance de hoy: `users_user` y `courses_course` (lo que pidió el
  cliente: alta/cambio/borrado de usuarios y cursos, cambio de password).
  Agregar otra tabla es un `CREATE TRIGGER ... EXECUTE FUNCTION
  audit_log_trigger()` más — la función ya es genérica.

### 3. Multi-moneda / precio por país
**Depende de**: `payments`.

- Requiere que el cliente decida (pregunta abierta, no técnica): ¿se cobra
  de verdad en cada moneda (Stripe Prices multi-currency) o solo se
  **muestra** una conversión aproximada y el cobro real es en una sola
  moneda? Cambia bastante el diseño de `Course.price` (una tabla
  `CoursePrice(course, currency, amount)` vs. un solo precio + tasa de
  conversión mostrada).

### 4. `access-control` (extiende `users`) — 🟡 parcialmente implementado
**Depende de**: nada nuevo (usa JWT/blacklist que ya existen).
**Puede ir en paralelo** con `courses`/`payments` — no bloquea ni bloquea.

- ✅ **`Device`** (fingerprint simple: `sha256(IP + user-agent)`, ver
  `users.access_control.register_device`) por usuario, límite
  `settings.MAX_DEVICES_PER_USER` (3 por cuenta, decisión del cliente —el
  plan original decía 2). Se revisa en cada login
  (`EmailTokenObtainPairSerializer.validate`): si el dispositivo ya estaba
  registrado (mismo IP + user-agent) solo actualiza `last_login`; si es uno
  nuevo y ya hay 3, **rechaza el login** (400, no expulsa al más viejo en
  silencio) pidiendo cerrar sesión en otro dispositivo. Corre bajo
  `select_for_update()` sobre la fila del usuario para que dos logins
  casi simultáneos desde dos dispositivos nuevos no se cuelen los dos.
  Admin (`DeviceAdmin`) puede ver los dispositivos de una cuenta y borrar
  uno para liberar un lugar.
- ✅ **Bloqueo manual de cuenta**: `User.is_blocked` (default `False`),
  activable solo desde `/admin/` — el login lo revisa antes que nada y
  responde 400 con un mensaje explícito ("Tu cuenta está bloqueada..."),
  distinto del bloqueo automático de abajo (ese sigue pendiente).
- ✅ **Sesión única activa** (`users.access_control.enforce_single_session`,
  llamada desde `EmailTokenObtainPairSerializer.validate`): al iniciar
  sesión, todos los `OutstandingToken` del usuario que no sean el recién
  emitido quedan en la blacklist (`token_blacklist`, ya instalado) — solo
  puede haber un refresh token vigente a la vez, así que un login nuevo
  cierra cualquier otra sesión abierta (no solo limita dispositivos, como sí
  hace `register_device`). Se descubrió y corrigió de paso un bug
  preexistente en `EmailTokenRefreshSerializer`: leía el `user_id` del
  refresh token **después** de que la rotación ya lo hubiera dejado en la
  blacklist, así que el endpoint de refresh siempre fallaba con "Token is
  blacklisted" — no había ningún test que lo cubriera antes de esto.
  **Nota sin resolver**: esto convive en tensión con
  `MAX_DEVICES_PER_USER = 3` — se pueden *registrar* 3 dispositivos, pero
  solo puede haber **una** sesión activa a la vez, así que entrar desde un
  dispositivo nuevo cierra la sesión de cualquier otro, aunque ambos estén
  dentro del límite de 3. Pendiente que el cliente decida qué quiere en
  realidad: ¿sesión única de verdad (y bajar el límite a 1 dispositivo) o
  hasta 3 sesiones concurrentes (y que la blacklist solo actúe al superar
  el cupo)?
- ✅ **El reset de contraseña cierra las demás sesiones**
  (`users.access_control.revoke_all_sessions`, llamado desde
  `PasswordResetConfirmSerializer.save`): a diferencia del login (que
  excluye el token recién emitido), acá se blacklistean **todos** los
  `OutstandingToken` sin excepción — no hay una sesión nueva que
  preservar. Sin esto, resetear la contraseña (el motivo típico es
  sospechar que alguien más tiene acceso) no serviría de nada si esa
  persona ya tenía un refresh token vigente.
- ⏳ Bloqueo temporal automático: extensión del throttling que ya existe,
  pero a nivel cuenta (no solo IP) tras N intentos fallidos — el campo
  `is_blocked` ya existe y podría reutilizarse para esto.
- ⏳ Panel admin: ver **sesiones** activas (no solo dispositivos) de un
  usuario, botón "cerrar sesión" (blacklist manual de su refresh token) —
  hoy `DeviceAdmin` deja borrar el registro de dispositivo (libera cupo para
  uno nuevo) pero no invalida el JWT que ya tiene emitido.

### 5. `mentorships`
**Depende de**: `courses` (para el caso "mentoría como beneficio tras
comprar") y `payments` (para el caso "mentoría de pago"), pero el agendamiento
en sí puede construirse independiente.

- Integración con Google Calendar API (crear evento + Google Meet link
  automático — es la opción con menos fricción, ya que Meet viene incluido
  al crear el evento vía API de Calendar, a diferencia de Zoom que requiere
  su propia cuenta/API por separado).
- Modelo `MentorshipSlot` (disponibilidad) + `MentorshipBooking` (reserva,
  tema, link generado).
- **Requiere Celery Beat** (no existe todavía, ver sección de infra abajo)
  para el recordatorio antes de la sesión.

### 6. `live-sessions` — 🟡 parcialmente implementado (recordatorio con Celery Beat)
**Depende de**: `courses` (se compra/registra igual que un curso).

- ✅ **Modelo mínimo `LiveSession`** (`course`, `starts_at` en UTC,
  `reminder_sent_at`) — todavía sin link de Meet/Zoom ni ventana de
  disponibilidad de grabación (queda pendiente, ver abajo).
- ✅ **Recordatorio 1 hora antes, con zona horaria por usuario**: la sesión
  arranca en un único instante absoluto (UTC) para todos los inscritos —
  no hay "hora distinta por país", es la misma emisión en vivo — pero cada
  quien debe *ver* ese instante convertido a su propia hora local (alguien
  en México, Panamá o Colombia comprando el mismo seminario). Por eso:
  - `User.timezone` (nuevo campo, IANA, ej. `America/Bogota`; default
    `America/Mexico_City` — sede de la empresa). Se puede mandar al
    registrarse (`RegisterSerializer`) o ajustar después con
    `PATCH /api/auth/me/` (`UpdateTimezoneSerializer`), validado contra
    `zoneinfo.available_timezones()`.
  - **Celery Beat** (`CELERY_BEAT_SCHEDULE`, cada 5 min) corre
    `live_sessions.tasks.send_live_session_reminders`: un barrido que
    busca `LiveSession` que arrancan dentro de
    `LIVE_SESSION_REMINDER_LEAD_MINUTES` (60 por defecto) y todavía no
    tienen `reminder_sent_at`, y encola
    `send_live_session_reminder_emails_task` por cada una (marcando
    `reminder_sent_at` de inmediato para no reenviar en la siguiente
    pasada). Es un barrido periódico, no una tarea agendada por evento
    (`apply_async(eta=...)`) — sobrevive a un reinicio del broker sin
    perder el recordatorio, que era el punto de meter Beat de verdad.
  - Esa segunda tarea junta a los inscritos activos en modalidad `live` de
    ese curso (**con cuenta o invitados** — los eventos de un solo día,
    justo el tipo de curso con sesión en vivo, se pueden comprar sin
    cuenta, ver `Course.is_one_day_event`; un invitado usa el huso de la
    sede, `settings.TIME_ZONE`, al no tener `User.timezone`) y les manda el
    correo (`users.mailer_client.send_live_session_reminder` →
    `POST /mailer/live-session-reminder`, plantilla nueva en `mailer/`) con
    la fecha/hora ya convertida (`starts_at.astimezone(ZoneInfo(...))`) —
    un correo fallido no detiene los demás (`try/except` por destinatario).
  - Nuevo servicio `celery-beat` en `compose.yml` (misma imagen que
    `backend`, comando `celery -A config beat`).
- ⏳ Pendiente: link de Meet/Zoom (o bandera "transmisión embebida"),
  ventana de disponibilidad de la grabación con expiración automática
  (`recording_available_until` + tarea periódica que revoque el acceso).

### 7. Notificaciones adicionales — 🟡 parcialmente implementado
**Depende de**: cada módulo que las dispara (pagos, mentorías, cursos en
vivo) — se van agregando conforme se construye cada uno, no es un módulo
aparte.

Requisito #11 (`requirements.md`): 8 eventos deben disparar correo. Estado:

| Evento | Estado | Dónde |
|---|---|---|
| Registro de cuenta | ✅ | `users.mailer_client.send_welcome_email` |
| Confirmación de pago | ✅ | `payments.emails.send_order_confirmation_email` (plantilla `sale-course`) |
| Recuperación de contraseña | ✅ | `users` — código de un solo uso, plantilla `code` |
| Recordatorio de curso en vivo | ✅ | `live_sessions` (ver punto 6) |
| **Acceso habilitado (sin pago)** | ✅ | Alta manual/cortesía (`AdminEnrollView`) — la compra pagada ya manda su propio correo (fila de arriba); esta es la otra vía de acceso, la que no pasa por `payments` |
| **Aviso de actualización de curso** | ✅ | Cambios de **contenido** (no ediciones menores como precio/descripción) |
| **Aviso de vencimiento de acceso** | ✅ | 7 y 1 día antes de que venza `Enrollment.expires_at` |
| Recordatorio de mentoría | ⏳ | Bloqueado: el módulo `mentorships` (punto 5) todavía no existe — no se puede recordar algo que no se puede agendar |

**Acceso habilitado sin pago** (`courses.emails.send_access_granted_notification`,
llamado desde `AdminEnrollView.post` justo después de crear/reactivar la
inscripción): plantilla `access-granted` nueva en `mailer/`. Nunca revienta
la petición si el mailer falla (`try/except` + log, mismo criterio que el
resto de `courses.emails`/`payments.emails`) — el acceso ya quedó otorgado,
perder el correo no debe deshacer el alta.

**Aviso de actualización de curso** (`courses/signals.py`, conectado en
`CoursesConfig.ready()`): decisión explícita del cliente — solo cambios de
**contenido** disparan el aviso, no cualquier guardado (evita saturar de
correos por ediciones de precio/descripción/estado). Vía señales de Django
sobre `Lesson`/`Material` (cubre tanto el admin como cualquier endpoint de
API futuro que los toque, sin instrumentar cada uno a mano):
- `Lesson` nueva → "se agregó una lección nueva".
- `Lesson.video` reemplazado (`pre_save` guarda el `video_id` anterior para
  compararlo en `post_save`) → "se actualizó el video de la lección". Un
  cambio de título/orden en la misma lección **no** dispara nada.
- `Material` nuevo (de curso o de lección) → "se agregó material nuevo".
  Editar un material existente no dispara nada.

Cada disparo encola `courses.tasks.send_course_updated_notifications_task`
(Celery, no bloquea el guardado en el admin/API) que recorre las
inscripciones **activas** de ese curso (con cuenta o invitado) y manda el
aviso a cada una — un correo fallido no detiene a los demás. Plantilla
`course-updated` nueva en `mailer/`.

**Aviso de vencimiento de acceso** (`courses.tasks.send_access_expiring_reminders`,
Celery Beat cada hora, agregado a `CELERY_BEAT_SCHEDULE`): mismo patrón de
barrido periódico que `live_sessions` (sobrevive a un reinicio del broker,
no depende de una tarea agendada por evento). Busca `Enrollment` activas
con `expires_at` seteado que entran en la ventana de 7 o 1 día antes de
vencer, y encola `send_access_expiring_notification_task` por cada una —
dos campos nuevos en `Enrollment` (`expiry_notice_7d_sent_at`/
`expiry_notice_1d_sent_at`) evitan reenviar el mismo aviso en la siguiente
pasada, igual que `LiveSession.reminder_sent_at`. Plantilla
`access-expiring` nueva en `mailer/`.

Nota: hoy casi ninguna inscripción tiene `expires_at` (queda `NULL` =
acceso indefinido; `enroll_user` siempre lo crea así) — el barrido solo
avisa a las que sí tengan un vencimiento seteado a mano. No se tocó la
lógica de expiración en sí (`Enrollment.is_active()` ya la revisaba
correctamente en tiempo de lectura); esto solo agrega el aviso previo, que
es lo que pidió el cliente.

- WhatsApp: pieza nueva de infraestructura (Twilio o WhatsApp Business API),
  mismo patrón que `mailer_client.py` — evaluar **después** de tener el
  correo transaccional cubriendo todos los casos, no en paralelo.

### 8. Frontend — ⏳ no iniciado
**Depende de**: cada módulo backend según se va construyendo — no tiene
sentido construir pantallas de un módulo que no existe todavía en la API.

- `frontend/` hoy es el scaffold sin tocar de `create-next-app` (Next.js) —
  container ya definido en `compose.yml`, pero cero pantallas propias
  construidas. Con `courses`/`payments`/`users`/`access-control` ya
  implementados en el backend, el frontend es lo que más le falta al
  proyecto para tener uso real.
- Orden natural: landing + registro/login → catálogo de cursos → checkout →
  dashboard del alumno (progreso, acceso a lecciones) → agenda de mentoría →
  clases en vivo → panel de admin (gestión de cursos/uploads/pagos).
- Mobile-first en cada pantalla desde el inicio, no como pase final.

## Infraestructura

- ✅ **Celery Beat**: servicio `celery-beat` en `compose.yml` (misma imagen
  que `backend`, comando `celery -A config beat`), agregado junto con el
  recordatorio de `live-sessions` (primer y único consumidor por ahora,
  ver arriba). `mentorships` reutilizará el mismo servicio para su propio
  recordatorio cuando se construya.

(El segundo bucket R2 privado ya está implementado — ver "Corrección de
arquitectura: video protegido" arriba.)

## Resumen del orden

```
courses ──┬──▶ payments (✅) ──▶ multi-moneda
          │
          ├──▶ mentorships (+ Celery Beat)
          │
          └──▶ live-sessions (+ Celery Beat)

access-control ──▶ (paralelo, sin dependencias nuevas)

frontend ──▶ va detrás de cada módulo backend, no adelante
```

`courses` es el módulo crítico: todo lo demás depende de él directa o
indirectamente, excepto `access-control` que es independiente.
