from django.contrib import admin
from .models import Visitor

# Register your models here.

@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = (
        'visitor_name',
        'relationship',
        'phone_number',
        'resident',
        'check_in_at',
        'check_out_at',
    )

    list_filter = (
        'check_in_at',
        'check_out_at',
    )

    search_fields = (
        'visitor_name',
        'relationship',
        'phone_number',
        'resident__username',
    )

    readonly_fields = (
        'created_at',
        'recorded_by',
    )
