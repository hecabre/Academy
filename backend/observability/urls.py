from django.urls import path

from .views import FrontendAlertView

urlpatterns = [
    path('frontend-alert/', FrontendAlertView.as_view(), name='frontend-alert'),
]
