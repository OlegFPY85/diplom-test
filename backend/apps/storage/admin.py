from django.contrib import admin
from .models import UserFile


@admin.register(UserFile)
class UserFileAdmin(admin.ModelAdmin):
    list_display = ('original_name', 'user', 'size', 'upload_date', 'download_count', 'is_public')
    list_filter = ('is_public', 'upload_date', 'user')
    search_fields = ('original_name', 'user__username', 'comment')
    readonly_fields = ('size', 'upload_date', 'last_download', 'download_count', 'public_url')
    ordering = ('-upload_date',)

    fieldsets = (
        (None, {
            'fields': ('user', 'file', 'original_name', 'comment')
        }),
        ('Статистика', {
            'fields': ('size', 'upload_date', 'last_download', 'download_count')
        }),
        ('Публичный доступ', {
            'fields': ('is_public', 'public_url')
        }),
    )