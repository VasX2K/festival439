from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from program.models import TimeSlot
from .models import User


class UserSlotInline(admin.TabularInline):
    model = TimeSlot
    fk_name = 'created_by'
    fields = ('event', 'venue', 'start', 'end', 'status')
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(User)
class FestivalUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Профиль', {'fields': ('name',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('Профиль', {'fields': ('name', 'email')}),)
    list_display = ('username', 'name', 'email', 'is_staff', 'is_active')
    search_fields = ('username', 'name', 'email')
    inlines = [UserSlotInline]
