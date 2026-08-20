from django.contrib import admin

from .models import Upload


@admin.register(Upload)
class UploadAdmin(admin.ModelAdmin):
    list_display = ('key', 'user', 'kind', 'visibility', 'folder', 'status', 'declared_size', 'created_at')
    list_filter = ('kind', 'visibility', 'status', 'folder')
    search_fields = ('key', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
    list_select_related = ('user',)
