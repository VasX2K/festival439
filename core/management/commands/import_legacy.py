from datetime import datetime
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from db.database import rows
from db.import_json import import_data
from festivals.models import Festival
from venues.models import Venue
from events.models import Event
from program.models import TimeSlot


class Command(BaseCommand):
    help = 'Перенос данных legacy SQLite в Django ORM без изменения идентификаторов'

    @transaction.atomic
    def handle(self, *args, **options):
        import_data()
        for model, entity in [(Festival, 'festivals'), (Venue, 'venues'), (Event, 'events'), (TimeSlot, 'slots')]:
            for row in rows(entity):
                pk = row.pop('id')
                if model == TimeSlot:
                    for field in ('start', 'end'):
                        row[field] = timezone.make_aware(datetime.fromisoformat(row[field]))
                model.objects.get_or_create(pk=pk, defaults=row)
            self.stdout.write(f'{entity}: {model.objects.count()}')
