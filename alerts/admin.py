from django.contrib import admin

from django.contrib import admin
from .models import Alert
 
 
@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display   = ['zone', 'severity', 'message', 'is_acknowledged', 'acknowledged_by', 'created_at']
    list_filter    = ['severity', 'is_acknowledged', 'zone']
    search_fields  = ['message', 'zone__name']
    ordering       = ['-created_at']
    readonly_fields = ['created_at', 'acknowledged_at']
    actions        = ['mark_acknowledged']
 
    def mark_acknowledged(self, request, queryset):
        queryset.update(is_acknowledged=True, acknowledged_by=request.user)
        self.message_user(request, f"{queryset.count()} tahadhari zimethibitishwa.")
    mark_acknowledged.short_description = "Thibitisha tahadhari zilizochaguliwa"
 
# Register your models here.
