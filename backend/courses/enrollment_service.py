from django.db import transaction

from .models import MODALITY_STANDARD, Course, Enrollment


class SoldOutError(Exception):
    """No quedan cupos para la modalidad solicitada."""


def enroll_user(
    user, course, modality=MODALITY_STANDARD, guest_email='', guest_name='', guest_phone='', bypass_capacity=False,
):
    """Crea (o reactiva) la inscripción a `course` en `modality`, verificando
    el cupo de forma atómica. `user=None` + `guest_email` es el caso de un
    curso de un solo día comprado sin cuenta (`Course.is_one_day_event`) —
    cuenta igual para el cupo, solo que queda identificado por correo en vez
    de por usuario.

    `select_for_update()` bloquea la fila del curso hasta que la transacción
    termina, serializando cualquier otro intento concurrente de inscribir
    gente en el mismo curso — sin esto, dos compras simultáneas por el
    último cupo podrían leer "1 disponible" al mismo tiempo y las dos
    inscribirse, dejando el curso sobrevendido. Con el lock, la segunda
    transacción espera a que la primera termine y vuelve a contar los cupos
    ya actualizados antes de decidir.

    Lanza `SoldOutError` si no hay cupo — el llamador decide qué hacer
    (rechazar el checkout, marcar la orden para revisión manual, etc.).

    `bypass_capacity=True` salta ese chequeo — usado para altas manuales de
    seminarios (ver `payments.manual.register_manual_order`): si alguien ya
    depositó, se le registra sin importar el cupo, aunque eso deje el curso
    "sobrevendido" en los números.
    """
    if user is None and not guest_email:
        raise ValueError('enroll_user requiere un usuario o un guest_email.')

    with transaction.atomic():
        locked_course = Course.objects.select_for_update().get(pk=course.pk)

        capacity = None if bypass_capacity else locked_course.capacity_for(modality)
        if capacity is not None:
            taken_qs = Enrollment.objects.filter(
                course=locked_course, modality=modality, status=Enrollment.STATUS_ACTIVE,
            )
            # Reinscribir al mismo usuario/invitado (reintento de webhook,
            # segunda compra del mismo correo) no debe contar contra su
            # propio cupo.
            taken_qs = taken_qs.exclude(user=user) if user is not None else taken_qs.exclude(guest_email=guest_email)
            if taken_qs.count() >= capacity:
                raise SoldOutError(
                    f'No hay cupos disponibles para "{locked_course.title}" (modalidad: {modality}).',
                )

        if user is not None:
            lookup = {'user': user, 'course': locked_course}
            defaults = {'status': Enrollment.STATUS_ACTIVE, 'expires_at': None, 'modality': modality}
        else:
            lookup = {'user': None, 'course': locked_course, 'guest_email': guest_email}
            defaults = {
                'status': Enrollment.STATUS_ACTIVE, 'expires_at': None, 'modality': modality,
                'guest_name': guest_name, 'guest_phone': guest_phone,
            }

        return Enrollment.objects.update_or_create(**lookup, defaults=defaults)[0]
