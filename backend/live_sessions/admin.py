from django.contrib import admin

from .models import LiveSession


@admin.register(LiveSession)
class LiveSessionAdmin(admin.ModelAdmin):
    list_display = ('course', 'starts_at', 'reminder_sent_at')
    list_filter = ('course',)
    list_select_related = ('course',)
