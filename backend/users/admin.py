from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Device, EmailVerificationCode, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ('email',)
    list_display = ('email', 'first_name', 'last_name', 'phone', 'is_verified', 'is_blocked', 'is_staff')
    list_filter = ('is_verified', 'is_blocked', 'is_staff', 'is_active')
    search_fields = ('email', 'first_name', 'last_name', 'phone')
    readonly_fields = ('date_joined', 'last_login')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Información personal', {'fields': ('first_name', 'last_name', 'phone')}),
        ('Permisos', {
            'fields': (
                'is_active', 'is_verified', 'is_blocked', 'is_staff', 'is_superuser', 'groups', 'user_permissions',
            ),
        }),
        ('Fechas', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'phone', 'password1', 'password2'),
        }),
    )


@admin.register(EmailVerificationCode)
class EmailVerificationCodeAdmin(admin.ModelAdmin):
    list_display = ('user', 'code', 'created_at', 'expires_at', 'is_used')
    search_fields = ('user__email', 'code')
    list_filter = ('is_used',)
    list_select_related = ('user',)


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    """Dispositivos registrados por cuenta — para que staff pueda ver cuántos
    tiene alguien y borrar uno (libera un lugar del límite de
    `settings.MAX_DEVICES_PER_USER`) si necesita entrar desde uno nuevo."""

    list_display = ('user', 'user_agent', 'ip_address', 'first_login', 'last_login')
    search_fields = ('user__email', 'ip_address', 'user_agent')
    list_filter = ('first_login',)
    list_select_related = ('user',)
    readonly_fields = ('fingerprint', 'first_login', 'last_login')
