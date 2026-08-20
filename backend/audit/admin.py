from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Solo lectura: la tabla la escribe el trigger de Postgres, nunca
    Django — permitir editar/borrar desde acá rompería la garantía de que
    es un registro inmutable de lo que pasó de verdad."""

    list_display = ('changed_at', 'table_name', 'operation', 'row_id', 'changed_by')
    list_filter = ('table_name', 'operation')
    search_fields = ('row_id',)
    list_select_related = ('changed_by',)
    readonly_fields = (
        'table_name', 'operation', 'row_id', 'changed_by', 'new_data', 'old_data', 'metadata', 'changed_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
