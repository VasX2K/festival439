from django.contrib import admin
from django.db.models import Count
from .models import TimeSlot


class TimeSlotInline(admin.TabularInline):
    model = TimeSlot
    extra = 0
    show_change_link = True


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ['event', 'venue', 'start', 'end', 'status', 'created_by']
    readonly_fields = ['created_by']
    list_filter = ['status', 'venue', 'event__festival', 'start']
    search_fields = ['event__title', 'venue__name', 'event__festival__name']
    list_select_related = ['event__festival', 'venue']
    date_hierarchy = 'start'
    ordering = ['start', 'id']
    list_per_page = 10

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('event__festival', 'venue')


def status_summary():
    return TimeSlot.objects.values('status').annotate(total=Count('pk'))
