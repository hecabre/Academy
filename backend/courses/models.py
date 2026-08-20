from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

# Modalidad de inscripción/compra. "standard" es el curso grabado de
# siempre (sin límite de cupo); "presential"/"live" son modalidades
# opcionales con cupo y precio propios (ver Course.is_presential/is_live).
MODALITY_STANDARD = 'standard'
MODALITY_PRESENTIAL = 'presential'
MODALITY_LIVE = 'live'
MODALITY_CHOICES = (
    (MODALITY_STANDARD, 'Estándar (grabado)'),
    (MODALITY_PRESENTIAL, 'Presencial'),
    (MODALITY_LIVE, 'En vivo'),
)


class Category(models.Model):
    """Etiqueta de temática (Marketing, Google Ads, Facebook Ads, TikTok
    Ads...) usada para filtrar el catálogo. Un curso puede tener varias
    (p.ej. "Facebook Ads" y también "Marketing")."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class Course(models.Model):
    """Un curso vendible: página de presentación + temario. Los cursos en
    `draft` solo son visibles para staff (ver `courses.views`)."""

    STATUS_DRAFT = 'draft'
    STATUS_PUBLISHED = 'published'
    STATUS_CHOICES = (
        (STATUS_DRAFT, 'Borrador'),
        (STATUS_PUBLISHED, 'Publicado'),
    )

    LEVEL_BEGINNER = 'beginner'
    LEVEL_ADVANCED = 'advanced'
    LEVEL_EXPERT = 'expert'
    LEVEL_CHOICES = (
        (LEVEL_BEGINNER, 'Iniciante'),
        (LEVEL_ADVANCED, 'Avanzado'),
        (LEVEL_EXPERT, 'Experto'),
    )

    title = models.CharField(max_length=200)
    # Único solo entre cursos NO borrados (ver constraint en Meta) — sin
    # esto, borrar suavemente "curso-x" dejaría ese slug inutilizable para
    # siempre, ya que el registro borrado nunca desaparece de la tabla.
    slug = models.SlugField(max_length=220)
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    # Debe ser un Upload público (banner/thumbnail de marketing).
    thumbnail = models.ForeignKey(
        'uploads.Upload', null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    categories = models.ManyToManyField(Category, blank=True, related_name='courses')
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default=LEVEL_BEGINNER)
    # Un solo precio por ahora (MXN implícito); multi-moneda es el punto 3 del plan.
    # Es el precio de la modalidad "standard" (curso grabado, sin cupo límite).
    price = models.DecimalField(
        max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)],
    )
    # Catálogo de Stripe (ver payments.stripe_client.sync_course_to_stripe):
    # el checkout siempre manda `stripe_price_id`, nunca arma el monto en el
    # momento, así el precio cobrado no puede desincronizarse del mostrado.
    stripe_product_id = models.CharField(max_length=255, blank=True, default='')
    stripe_price_id = models.CharField(max_length=255, blank=True, default='')
    # Precio con el que se generó `stripe_price_id` por última vez — permite
    # detectar si hace falta re-sincronizar sin tener que preguntarle a Stripe.
    stripe_synced_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Modalidades opcionales, con cupo y precio propios. Un curso puede ser
    # presencial y en vivo a la vez (independientes entre sí, y de la
    # modalidad "standard" de arriba).
    is_presential = models.BooleanField(default=False)
    presential_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
    )
    presential_capacity = models.PositiveIntegerField(null=True, blank=True)
    # Dónde se imparte el curso presencial. Ambos viajan al correo de
    # confirmación de entrada (mailer: `location` / `locationLink` en
    # `presential-course.hbs`): el texto es lo que se lee, el link es a
    # dónde lleva al tocarlo.
    location = models.CharField(max_length=255, blank=True, default='')
    location_link = models.URLField(max_length=500, blank=True, default='')
    stripe_presential_price_id = models.CharField(max_length=255, blank=True, default='')
    stripe_synced_presential_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    is_live = models.BooleanField(default=False)
    live_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
    )
    live_capacity = models.PositiveIntegerField(null=True, blank=True)
    stripe_live_price_id = models.CharField(max_length=255, blank=True, default='')
    stripe_synced_live_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Eventos de un solo día (talleres/seminarios presenciales o en vivo en
    # una fecha puntual): se pueden comprar sin cuenta ni sesión iniciada —
    # ver payments.serializers.CheckoutSerializer / payments.views.CheckoutView.
    is_one_day_event = models.BooleanField(default=False)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Borrado suave (ver `soft_delete`, usado por `DELETE /api/courses/<slug>/`,
    # solo staff): nunca se borra la fila — Enrollment/Order que apuntan a
    # este curso quedan intactas, a diferencia del borrado real desde
    # /admin/ (bloqueado si hay inscripciones activas, ver
    # `CourseAdmin.has_delete_permission`). Un curso borrado desaparece del
    # catálogo/detalle y ya no se puede comprar ni inscribir gente nueva.
    deleted_at = models.DateTimeField(null=True, blank=True, default=None)

    class Meta:
        ordering = ['title']
        constraints = [
            models.CheckConstraint(condition=models.Q(price__gte=0), name='course_price_gte_0'),
            models.CheckConstraint(
                condition=models.Q(presential_price__isnull=True) | models.Q(presential_price__gte=0),
                name='course_presential_price_gte_0',
            ),
            models.CheckConstraint(
                condition=models.Q(live_price__isnull=True) | models.Q(live_price__gte=0),
                name='course_live_price_gte_0',
            ),
            models.UniqueConstraint(
                fields=['slug'], condition=models.Q(deleted_at__isnull=True), name='course_slug_unique_when_not_deleted',
            ),
        ]

    def __str__(self):
        return self.title

    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save(update_fields=['deleted_at'])

    def clean(self):
        super().clean()
        if self.is_presential and (self.presential_price is None or self.presential_capacity is None):
            raise ValidationError('Un curso presencial necesita precio y cupo.')
        if self.is_live and (self.live_price is None or self.live_capacity is None):
            raise ValidationError('Un curso en vivo necesita precio y cupo.')

    def price_for(self, modality):
        if modality == MODALITY_PRESENTIAL:
            return self.presential_price
        if modality == MODALITY_LIVE:
            return self.live_price
        return self.price

    def capacity_for(self, modality):
        """None = sin límite de cupo (la modalidad "standard" siempre es
        así; presencial/en vivo tienen cupo obligatorio si están activas)."""
        if modality == MODALITY_PRESENTIAL:
            return self.presential_capacity
        if modality == MODALITY_LIVE:
            return self.live_capacity
        return None

    def stripe_price_id_for(self, modality):
        if modality == MODALITY_PRESENTIAL:
            return self.stripe_presential_price_id
        if modality == MODALITY_LIVE:
            return self.stripe_live_price_id
        return self.stripe_price_id

    def available_seats(self, modality):
        """None = sin límite. Cuenta inscripciones activas en esa
        modalidad — usado como chequeo informativo (no atómico) antes de
        iniciar un checkout; el chequeo que realmente previene sobreventa
        vive en `courses.enrollment_service.enroll_user`."""
        capacity = self.capacity_for(modality)
        if capacity is None:
            return None
        taken = self.enrollments.filter(modality=modality, status=Enrollment.STATUS_ACTIVE).count()
        return max(capacity - taken, 0)


class Module(models.Model):
    """Sección del temario de un curso; agrupa lecciones."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.course.title} — {self.title}'


class Lesson(models.Model):
    """Una lección dentro de un módulo. `video` apunta a un Upload privado
    ya validado — para reemplazar el video sin recrear el curso, basta con
    apuntar este campo a un Upload nuevo (edición in-place)."""

    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=0)
    # Debe ser un Upload privado, kind=video, confirmado. Reemplazable sin
    # tocar el curso: solo se actualiza este FK a un Upload nuevo.
    video = models.ForeignKey(
        'uploads.Upload', null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.module.course.title} — {self.title}'

    @property
    def course(self):
        """Atajo para no navegar `lesson.module.course` en cada permiso/vista."""
        return self.module.course


class Material(models.Model):
    """Archivo descargable asociado a un curso completo o a una lección
    puntual (uno de los dos FKs, no necesariamente ambos)."""

    course = models.ForeignKey(Course, null=True, blank=True, on_delete=models.CASCADE, related_name='materials')
    lesson = models.ForeignKey(Lesson, null=True, blank=True, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=200)
    file = models.ForeignKey('uploads.Upload', on_delete=models.CASCADE, related_name='+')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.title

    @property
    def related_course(self):
        """El curso al que pertenece, venga directo (`course`) o vía `lesson`."""
        return self.course or self.lesson.course


class Enrollment(models.Model):
    """Acceso a un curso. Se crea manualmente (admin, para el caso de
    transferencia bancaria) o automáticamente al confirmarse un cobro.

    `user` es nulo para invitados: los cursos de un solo día
    (`Course.is_one_day_event`) se pueden comprar sin cuenta, así que su
    "inscripción" queda identificada por `guest_email` en vez de un
    usuario — pero cuenta igual para el cupo (`Course.available_seats`)."""

    STATUS_ACTIVE = 'active'
    STATUS_EXPIRED = 'expired'
    STATUS_REVOKED = 'revoked'
    STATUS_CHOICES = (
        (STATUS_ACTIVE, 'Activa'),
        (STATUS_EXPIRED, 'Expirada'),
        (STATUS_REVOKED, 'Revocada'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name='enrollments',
    )
    guest_email = models.EmailField(blank=True, default='')
    guest_name = models.CharField(max_length=200, blank=True, default='')
    guest_phone = models.CharField(max_length=20, blank=True, default='')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    # En qué modalidad se inscribió (afecta el cupo consumido, ver
    # Course.available_seats/enrollment_service.enroll_user). Un usuario
    # solo puede tener una inscripción por curso (elige una modalidad).
    modality = models.CharField(max_length=10, choices=MODALITY_CHOICES, default=MODALITY_STANDARD)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    # Evitan reenviar el aviso de vencimiento en cada pasada del barrido
    # periódico (ver `courses.tasks.send_access_expiring_reminders`) — se
    # marcan apenas se encola el correo, igual que `LiveSession.reminder_sent_at`.
    expiry_notice_7d_sent_at = models.DateTimeField(null=True, blank=True)
    expiry_notice_1d_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'course')
        constraints = [
            models.CheckConstraint(
                condition=models.Q(user__isnull=False) | ~models.Q(guest_email=''),
                name='enrollment_has_user_or_guest_email',
            ),
        ]

    def __str__(self):
        who = self.user.email if self.user else f'invitado:{self.guest_email}'
        return f'{who} → {self.course.title} ({self.status})'

    def is_active(self):
        """False si está revocada/expirada — usado como el chequeo real de
        acceso (`status == active` solo no basta, hay que revisar `expires_at`)."""
        if self.status != self.STATUS_ACTIVE:
            return False
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True


class LessonProgress(models.Model):
    """Marca si un usuario completó una lección; base para el % de avance del curso."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesson_progress')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='progress_entries')
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'lesson')

    def __str__(self):
        return f'{self.user.email} — {self.lesson.title}'
