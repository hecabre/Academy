from django.db import models


class LiveSession(models.Model):
    """Una emisión en vivo (seminario/webinar) de un curso con modalidad
    `live`. `starts_at` se guarda en UTC (Django lo hace por default) —
    es un único instante real para todos los inscritos, sin importar su
    país. El recordatorio (ver `live_sessions.tasks`) se dispara para
    todos a la vez, pero cada quien lo ve en su propia hora local según
    `User.timezone`."""

    course = models.ForeignKey('courses.Course', on_delete=models.CASCADE, related_name='live_sessions')
    starts_at = models.DateTimeField('inicia')
    # Se llena la primera vez que el barrido periódico (Celery Beat,
    # `live_sessions.tasks.send_live_session_reminders`) manda el
    # recordatorio — evita reenviarlo en la siguiente pasada.
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['starts_at']
        verbose_name = 'sesión en vivo'
        verbose_name_plural = 'sesiones en vivo'

    def __str__(self):
        return f'{self.course.title} — {self.starts_at:%Y-%m-%d %H:%M} UTC'
