from rest_framework import serializers

PRIORITY_CHOICES = ('urgent', 'high', 'medium', 'low', 'none')


class FrontendAlertSerializer(serializers.Serializer):
    """Body de POST /api/observability/frontend-alert/ — el panel de
    administración lo usa para reportar fallas que el usuario no puede
    resolver por sí mismo (ej. una subida a R2 que nunca terminó de
    validarse), convirtiéndolas en un issue de Plane igual que las
    alertas que ya dispara el propio backend."""

    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    priority = serializers.ChoiceField(choices=PRIORITY_CHOICES, default='high')
