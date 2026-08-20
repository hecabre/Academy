import logging

from django.contrib import admin, messages

from .models import Category, Course, Enrollment, Lesson, LessonProgress, Material, Module

logger = logging.getLogger(__name__)


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'slug', 'level', 'status', 'price',
        'is_presential', 'is_live', 'is_one_day_event', 'deleted_at', 'updated_at',
    )
    list_filter = ('status', 'level', 'categories', 'is_presential', 'is_live', 'is_one_day_event')
    search_fields = ('title', 'slug')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('categories',)
    readonly_fields = (
        'stripe_product_id', 'stripe_price_id', 'stripe_synced_price',
        'stripe_presential_price_id', 'stripe_synced_presential_price',
        'stripe_live_price_id', 'stripe_synced_live_price',
    )
    inlines = [ModuleInline]

    def has_delete_permission(self, request, obj=None):
        """Borrado real y permanente (a diferencia del borrado suave vía
        `DELETE /api/courses/<slug>/`, ver `Course.soft_delete`) — bloqueado
        si el curso tiene inscripciones activas, porque `on_delete=CASCADE`
        destruiría esas `Enrollment` (y las `Order` que las originaron) sin
        forma de recuperarlas. Se puede seguir borrando un curso sin
        alumnos activos (ej. uno de prueba, o ya desactivado antes)."""
        if obj is not None and obj.enrollments.filter(status=Enrollment.STATUS_ACTIVE).exists():
            return False
        return super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        """Sincroniza el Product/Price de Stripe cada vez que staff guarda
        un curso desde el admin — así el catálogo de Stripe nunca queda
        desactualizado esperando a que alguien lo compre. Si Stripe falla
        (claves mal puestas, sin red), el curso se guarda igual: el checkout
        vuelve a intentar la sincronización justo antes de cobrar."""
        super().save_model(request, obj, form, change)
        needs_sync = (obj.price and obj.price > 0) or obj.is_presential or obj.is_live
        if needs_sync:
            from payments.stripe_client import sync_course_to_stripe
            try:
                sync_course_to_stripe(obj)
            except Exception:
                logger.exception('Error sincronizando curso %s con Stripe', obj.pk)
                self.message_user(
                    request,
                    'El curso se guardó, pero no se pudo sincronizar con Stripe '
                    '(se reintentará automáticamente en el próximo checkout).',
                    level=messages.WARNING,
                )


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order')
    list_filter = ('course',)
    list_select_related = ('course',)
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'module', 'order', 'video')
    list_filter = ('module__course',)
    list_select_related = ('module', 'video')


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'lesson', 'order')
    list_select_related = ('course', 'lesson')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'guest_email', 'guest_phone', 'course', 'modality', 'status', 'enrolled_at', 'expires_at')
    list_filter = ('status', 'modality', 'course')
    search_fields = ('user__email', 'guest_email', 'guest_phone', 'course__title')
    list_select_related = ('user', 'course')


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'lesson', 'completed_at')
    list_filter = ('lesson__module__course',)
    search_fields = ('user__email',)
    list_select_related = ('user', 'lesson')
