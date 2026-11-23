from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Создать локальную учебную учетную запись, не меняя существующие'

    def handle(self, *args, **options):
        user, created = get_user_model().objects.get_or_create(
            username='student', defaults={'is_staff': True, 'is_superuser': True, 'first_name': 'Василий'})
        if created:
            user.set_password('Festival439!2026')
            user.save()
        self.stdout.write('Демо-пользователь student готов')
