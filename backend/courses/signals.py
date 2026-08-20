from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Lesson, Material
from .tasks import send_course_updated_notifications_task


@receiver(pre_save, sender=Lesson)
def _stash_previous_video(sender, instance, **kwargs):
    """Guarda el `video_id` anterior en la instancia para que `_lesson_saved`
    pueda distinguir "se reemplazó el video" de cualquier otro campo que
    haya cambiado (título, orden) — esos no cuentan como actualización de
    contenido."""
    if instance.pk:
        instance._previous_video_id = Lesson.objects.filter(pk=instance.pk).values_list('video_id', flat=True).first()
    else:
        instance._previous_video_id = None


@receiver(post_save, sender=Lesson)
def _lesson_saved(sender, instance, created, **kwargs):
    course = instance.module.course
    if created:
        summary = f'Se agregó una nueva lección: "{instance.title}".'
    elif instance.video_id is not None and instance.video_id != getattr(instance, '_previous_video_id', None):
        summary = f'Se actualizó el video de la lección "{instance.title}".'
    else:
        return
    send_course_updated_notifications_task.delay(course.id, summary)


@receiver(post_save, sender=Material)
def _material_saved(sender, instance, created, **kwargs):
    if not created:
        return
    course = instance.related_course
    if course is None:
        return
    summary = f'Se agregó material nuevo: "{instance.title}".'
    send_course_updated_notifications_task.delay(course.id, summary)
