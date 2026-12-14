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

    actions = ['cancel_active']

    def has_cancel_permission(self, request):
        return request.user.has_perm('program.cancel_timeslot')

    @admin.action(permissions=['cancel'], description='Отменить выбранные активные интервалы')
    def cancel_active(self, request, queryset):
        count = queryset.active().update(status=TimeSlot.Status.CANCELLED)
        self.message_user(request, f'Отменено интервалов: {count}')

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('event__festival', 'venue')


def status_summary():
    return TimeSlot.objects.values('status').annotate(total=Count('pk'))
