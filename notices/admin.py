from django.contrib import admin
from .models import Notice


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'target_category',
        'is_published',
        'is_active',
        'created_by',
        'created_at',
        'expires_at',
    )

    list_filter = (
        'is_published',
        'is_active',
        'target_category',
    )

    search_fields = ('title', 'message')