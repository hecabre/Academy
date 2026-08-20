from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import FrontendAlertSerializer
from .tasks import create_plane_issue_task


class FrontendAlertView(APIView):
    """Único punto de entrada HTTP de esta app: deja que el panel de
    administración (frontend) reporte una falla como issue de Plane,
    reutilizando la misma tarea de Celery que ya disparan las alertas
    internas del backend (`observability.alerts`)."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = FrontendAlertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        description_html = f'<p>{data["description"]}</p>' if data['description'] else ''
        create_plane_issue_task.delay(
            title=data['title'],
            description_html=description_html,
            priority=data['priority'],
        )
        return Response({'detail': 'Alerta encolada.'}, status=202)
