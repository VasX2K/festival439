from django.contrib import admin
from program.admin import TimeSlotInline
from .models import Venue


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ['name', 'capacity', 'address']
    search_fields = ['name', 'address']
    ordering = ['name']
    prepopulated_fields = {'slug': ['name']}
    inlines = [TimeSlotInline]
