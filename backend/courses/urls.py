from django.urls import path

from .admin_views import (
    CategoryAdminDetailView,
    CategoryAdminListCreateView,
    CourseAdminDetailView,
    CourseAdminListCreateView,
    EnrollmentAdminDetailView,
    EnrollmentAdminListView,
    LessonAdminDetailView,
    LessonAdminListCreateView,
    MaterialAdminDetailView,
    MaterialAdminListCreateView,
    ModuleAdminDetailView,
    ModuleAdminListCreateView,
)
from .views import (
    AdminEnrollView,
    CategoryListView,
    CourseDetailView,
    CourseListView,
    CourseProgressView,
    LessonCompleteView,
    LessonHLSView,
    LessonVideoView,
    MaterialCreateView,
    MaterialDownloadView,
)

urlpatterns = [
    path('', CourseListView.as_view(), name='course-list'),
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('enroll/', AdminEnrollView.as_view(), name='course-admin-enroll'),
    path('materials/', MaterialCreateView.as_view(), name='material-create'),
    path('materials/<int:material_id>/download/', MaterialDownloadView.as_view(), name='material-download'),

    # Panel de administración propio (no /admin/ de Django) — todo requiere
    # is_staff (permissions.IsAdminUser, ver courses.admin_views).
    path('admin/categories/', CategoryAdminListCreateView.as_view(), name='category-admin-list-create'),
    path('admin/categories/<int:pk>/', CategoryAdminDetailView.as_view(), name='category-admin-detail'),
    path('admin/courses/', CourseAdminListCreateView.as_view(), name='course-admin-list-create'),
    path('admin/courses/<int:pk>/', CourseAdminDetailView.as_view(), name='course-admin-detail'),
    path('admin/modules/', ModuleAdminListCreateView.as_view(), name='module-admin-list-create'),
    path('admin/modules/<int:pk>/', ModuleAdminDetailView.as_view(), name='module-admin-detail'),
    path('admin/lessons/', LessonAdminListCreateView.as_view(), name='lesson-admin-list-create'),
    path('admin/lessons/<int:pk>/', LessonAdminDetailView.as_view(), name='lesson-admin-detail'),
    path('admin/materials/', MaterialAdminListCreateView.as_view(), name='material-admin-list-create'),
    path('admin/materials/<int:pk>/', MaterialAdminDetailView.as_view(), name='material-admin-detail'),
    path('admin/enrollments/', EnrollmentAdminListView.as_view(), name='enrollment-admin-list'),
    path('admin/enrollments/<int:pk>/', EnrollmentAdminDetailView.as_view(), name='enrollment-admin-detail'),

    path('<slug:slug>/', CourseDetailView.as_view(), name='course-detail'),
    path('<slug:slug>/progress/', CourseProgressView.as_view(), name='course-progress'),
    path('<slug:slug>/lessons/<int:lesson_id>/video/', LessonVideoView.as_view(), name='lesson-video'),
    path(
        '<slug:slug>/lessons/<int:lesson_id>/hls/<path:subpath>', LessonHLSView.as_view(), name='lesson-hls',
    ),
    path('<slug:slug>/lessons/<int:lesson_id>/complete/', LessonCompleteView.as_view(), name='lesson-complete'),
]
