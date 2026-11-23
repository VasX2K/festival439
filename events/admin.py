from django.contrib import admin
from program.admin import TimeSlotInline
from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'festival', 'kind', 'expected_guests']
    list_filter = ['festival', 'kind']
    search_fields = ['title', 'festival__name']
    list_select_related = ['festival']
    inlines = [TimeSlotInline]
