from django.contrib import admin
from .models import Visitor


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = (
        'visitor_name', 'relationship', 'phone_number', 'resident',
        'status', 'expected_visit_at', 'check_in_at', 'check_out_at',
        'approved_by', 'recorded_by',
    )
    list_filter = ('status', 'expected_visit_at', 'check_in_at', 'check_out_at')
    search_fields = ('visitor_name', 'relationship', 'phone_number', 'resident__username', 'resident__full_name')
    readonly_fields = ('created_at', 'reviewed_at', 'check_in_at', 'check_out_at', 'recorded_by')
