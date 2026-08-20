from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Fila que un trigger de Postgres (`audit_log_trigger`, ver la
    migración inicial de esta app) inserta automáticamente en cada
    INSERT/UPDATE/DELETE sobre `users_user` y `courses_course` — nunca se
    escribe desde Django, `managed = False` porque el trigger es dueño de
    la tabla. `changed_by` se llena vía la variable de sesión de Postgres
    `audit.user_id`, que pone `audit.middleware.AuditActorMiddleware` en
    cada request autenticado. En `users_user`, el password nunca se
    guarda (ni siquiera el hash) — el trigger lo quita del JSON y en su
    lugar deja `metadata.password_changed = true`."""

    OPERATION_INSERT = 'INSERT'
    OPERATION_UPDATE = 'UPDATE'
    OPERATION_DELETE = 'DELETE'

    table_name = models.CharField(max_length=100)
    operation = models.CharField(max_length=10)
    row_id = models.CharField(max_length=64)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.DO_NOTHING,
        db_column='changed_by_id', related_name='+',
    )
    new_data = models.JSONField(null=True, blank=True)
    old_data = models.JSONField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    changed_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'audit_log'
        ordering = ['-changed_at']
        verbose_name = 'registro de auditoría'
        verbose_name_plural = 'registros de auditoría'

    def __str__(self):
        return f'{self.table_name}#{self.row_id} {self.operation} ({self.changed_at:%Y-%m-%d %H:%M})'
