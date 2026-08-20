from django.urls import path

from .views import (
    AbortUploadView,
    CompleteMultipartUploadView,
    ConfirmUploadView,
    PlaybackUrlView,
    PresignedUploadView,
    UploadStatusView,
)

urlpatterns = [
    path('presign/', PresignedUploadView.as_view(), name='presign-upload'),
    path('confirm/', ConfirmUploadView.as_view(), name='confirm-upload'),
    path('complete/', CompleteMultipartUploadView.as_view(), name='complete-upload'),
    path('abort/', AbortUploadView.as_view(), name='abort-upload'),
    path('<int:pk>/status/', UploadStatusView.as_view(), name='upload-status'),
    path('<int:pk>/playback-url/', PlaybackUrlView.as_view(), name='upload-playback-url'),
]
