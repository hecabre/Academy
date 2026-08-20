from rest_framework.permissions import BasePermission

from .models import Enrollment


def user_is_enrolled(user, course):
    if not user or not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    enrollment = Enrollment.objects.filter(user=user, course=course).first()
    return bool(enrollment and enrollment.is_active())


class IsEnrolledInCourse(BasePermission):
    """Requiere que el usuario tenga una inscripción activa en el curso del
    objeto (Course o Lesson, ambos exponen `.course`) — o sea staff."""

    def has_object_permission(self, request, view, obj):
        course = obj if hasattr(obj, 'modules') else obj.course
        return user_is_enrolled(request.user, course)
