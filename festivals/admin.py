from django.contrib import admin
from .models import Festival


@admin.register(Festival)
class FestivalAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'start_date', 'end_date']
    search_fields = ['name', 'city']
    list_filter = ['city']
    prepopulated_fields = {'slug': ['name']}
