from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from users.models import User


class Command(BaseCommand):
    help = 'Настройка группы менеджеров программы'

    def add_arguments(self, parser):
        parser.add_argument('--username')

    @transaction.atomic
    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name='Менеджеры программы')
        permissions = Permission.objects.filter(
            content_type__app_label='program', content_type__model='timeslot',
            codename__in=['view_timeslot', 'change_timeslot', 'cancel_timeslot'])
        group.permissions.add(*permissions)
        if options['username']:
            User.objects.get(username=options['username']).groups.add(group)
        self.stdout.write(group.name)
