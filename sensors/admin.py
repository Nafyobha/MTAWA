from django.contrib import admin

from django.contrib import admin
from .models import Zone, SensorReading
 
 
@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display  = ['name', 'depth', 'location', 'is_active']
    list_filter   = ['is_active']
    search_fields = ['name', 'location']
 
 
@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    list_display  = ['zone', 'methane_level', 'temperature', 'pressure', 'status', 'timestamp']
    list_filter   = ['status', 'zone']
    ordering      = ['-timestamp']
    readonly_fields = ['timestamp']
 
# Register your models here.
