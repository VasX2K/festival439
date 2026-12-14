from datetime import timedelta, datetime, time
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, IntegrityError, transaction
from django.test import TestCase, Client, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from stages.pr01 import duration_minutes, fits_capacity
from stages.pr02 import overlaps, search_events
from stages.storage import load_json, save_json
from stages.domain import Venue as ConsoleVenue, TimeSlot as ConsoleSlot
from festivals.models import Festival
from venues.models import Venue
from venues.forms import VenueForm
from events.models import Event
from program.models import TimeSlot
from program.forms import TimeSlotForm


class PythonTests(TestCase):
    def test_duration(self):
        self.assertEqual(duration_minutes('2035-01-01T12:00', '2035-01-01T13:30'), 90)

    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            duration_minutes('2035-01-01T12:00', '2035-01-01T11:00')

    def test_capacity_boundary(self):
        self.assertTrue(fits_capacity(100, 100))
        self.assertFalse(fits_capacity(101, 100))

    def test_adjacent_intervals(self):
        self.assertFalse(overlaps('12:00', '13:00', '13:00', '14:00'))

    def test_intersection(self):
        self.assertTrue(overlaps('12:00', '14:00', '13:00', '15:00'))

    def test_search_case_insensitive(self):
        self.assertEqual(len(search_events([{'title': 'Музыка'}], 'МУЗ')), 1)

    def test_json_round_trip(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'events.json'
            save_json(path, [{'title': 'Фестиваль'}])
            self.assertEqual(load_json(path)[0]['title'], 'Фестиваль')

    def test_json_missing(self):
        with TemporaryDirectory() as directory:
            self.assertEqual(load_json(Path(directory) / 'none.json'), [])

    def test_json_corrupted(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.json'
            path.write_text('{invalid', encoding='utf-8')
            with self.assertRaises(ValueError):
                load_json(path)

    def test_console_objects(self):
        venue = ConsoleVenue(1, 'Сцена', 'stage', 100, 'Москва', '')
        self.assertTrue(venue.accepts(100))
        self.assertFalse(venue.accepts(101))
        a = ConsoleSlot(1, 1, 1, '12:00', '14:00', 'ACTIVE')
        b = ConsoleSlot(2, 2, 1, '13:00', '15:00', 'ACTIVE')
        self.assertTrue(a.conflicts(b))
        a.cancel()
        self.assertFalse(a.conflicts(b))


class ProjectTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        day = timezone.localdate() + timedelta(days=30)
        cls.start = timezone.make_aware(datetime.combine(day, time(12)))
        cls.end = cls.start + timedelta(hours=1)
        cls.festival = Festival.objects.create(name='Тест', slug='test', city='Москва',
                                               start_date=day, end_date=day + timedelta(days=1))
        cls.venue = Venue.objects.create(name='Сцена', slug='stage', capacity=100, address='Москва')
        cls.other_venue = Venue.objects.create(name='Зал', slug='hall', capacity=50, address='Москва')
        cls.event = Event.objects.create(festival=cls.festival, title='Концерт', kind='concert', expected_guests=80)
        cls.other_event = Event.objects.create(festival=cls.festival, title='Лекция', kind='talk', expected_guests=20)
        cls.slot = TimeSlot.objects.create(event=cls.event, venue=cls.venue, start=cls.start, end=cls.end)
        cls.staff = get_user_model().objects.create_user('staff', password='test-password', is_staff=True)
        cls.viewer = get_user_model().objects.create_user('viewer', password='test-password')

        cls.slot.created_by = cls.staff
        cls.slot.save()

    def payload(self, **changes):
        result = {'event': self.other_event.pk, 'venue': self.other_venue.pk,
                  'start': timezone.localtime(self.start).strftime('%Y-%m-%dT%H:%M'),
                  'end': timezone.localtime(self.end).strftime('%Y-%m-%dT%H:%M'), 'status': 'ACTIVE'}
        result.update(changes)
        return result

    def test_public_pages(self):
        for url in ['/', '/events/', '/venues/', '/festivals/', '/statistics/', '/about/',
                    self.event.get_absolute_url(),
                    self.venue.get_absolute_url(), self.festival.get_absolute_url()]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_program_annotation_result_and_display(self):
        self.client.force_login(self.staff)
        response = self.client.get('/program/')
        slot = next(s for s in response.context['page_obj'] if s.pk == self.slot.pk)
        self.assertEqual(slot.venue_name, 'Сцена')
        self.assertEqual(slot.event_title, 'Концерт')
        self.assertEqual(slot.festival_name, 'Тест')
        self.assertEqual(slot.capacity_margin, 20)
        self.assertContains(response, 'Запас вместимости: 20 мест')
        row = TimeSlot.objects.with_details().values('venue_name', 'capacity_margin').get(pk=self.slot.pk)
        self.assertEqual(row, {'venue_name': 'Сцена', 'capacity_margin': 20})

    def test_program_filter(self):
        self.client.force_login(self.staff)
        response = self.client.get('/program/', {'q': 'Концерт', 'venue': self.venue.pk})
        self.assertEqual(response.context['page_obj'].paginator.count, 1)

    def test_invalid_filter_no_crash(self):
        self.client.force_login(self.staff)
        response = self.client.get('/program/', {'venue': 'bad', 'date': 'bad', 'sort': 'injection'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['filter_form'].is_valid())
        self.assertEqual(response.context['page_obj'].paginator.count, 0)

    def test_filter_pagination_preserves_query(self):
        self.client.force_login(self.staff)
        for i in range(7):
            TimeSlot.objects.create(created_by=self.staff, event=self.other_event, venue=self.other_venue,
                                    start=self.start + timedelta(minutes=i), end=self.end)
        response = self.client.get('/program/', {'q': 'Лекция', 'page': 2})
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertIn('q=', response.context['page_query'])
        self.assertEqual(response.context['page_obj'].paginator.count, 7)

    def test_create_form_valid(self):
        self.assertTrue(TimeSlotForm(self.payload()).is_valid())

    def test_conflict_rejected(self):
        form = TimeSlotForm(self.payload(venue=self.venue.pk))
        self.assertFalse(form.is_valid())
        self.assertIn('venue', form.errors)

    def test_capacity_rejected(self):
        form = TimeSlotForm(self.payload(event=self.event.pk))
        self.assertFalse(form.is_valid())
        self.assertIn('venue', form.errors)

    def test_reverse_interval_rejected(self):
        form = TimeSlotForm(self.payload(end=self.payload()['start']))
        self.assertFalse(form.is_valid())
        self.assertIn('end', form.errors)

    def test_past_rejected(self):
        past = timezone.localtime(timezone.now() - timedelta(days=2))
        form = TimeSlotForm(self.payload(start=past.strftime('%Y-%m-%dT%H:%M'),
                                         end=(past + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')))
        self.assertFalse(form.is_valid())
        self.assertIn('start', form.errors)

    def test_outside_festival_rejected(self):
        start = timezone.localtime(self.start + timedelta(days=5))
        form = TimeSlotForm(self.payload(start=start.strftime('%Y-%m-%dT%H:%M'),
                                         end=(start + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')))
        self.assertFalse(form.is_valid())

    def test_edit_excludes_self(self):
        form = TimeSlotForm(self.payload(event=self.event.pk, venue=self.venue.pk), instance=self.slot)
        self.assertTrue(form.is_valid(), form.errors)

    def test_cancelled_not_blocking(self):
        self.slot.status = 'CANCELLED'
        self.slot.save()
        self.assertTrue(TimeSlotForm(self.payload(venue=self.venue.pk)).is_valid())

    def test_completed_not_blocking(self):
        self.slot.status = 'COMPLETED'
        self.slot.save()
        self.assertFalse(TimeSlot.objects.overlapping(self.start, self.end).exists())

    def test_adjacent_slot_allowed(self):
        local_end = timezone.localtime(self.end)
        form = TimeSlotForm(self.payload(venue=self.venue.pk,
                                         start=local_end.strftime('%Y-%m-%dT%H:%M'),
                                         end=(local_end + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')))
        self.assertTrue(form.is_valid(), form.errors)

    def test_anonymous_cannot_modify(self):
        self.assertEqual(self.client.post('/program/new/', self.payload()).status_code, 302)
        self.assertEqual(TimeSlot.objects.count(), 1)

    def test_regular_user_creates_own_slot(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.post('/program/new/', self.payload()).status_code, 302)
        self.assertEqual(TimeSlot.objects.filter(created_by=self.viewer).count(), 1)

    def test_staff_creates(self):
        self.client.force_login(self.staff)
        response = self.client.post('/program/new/', self.payload())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(TimeSlot.objects.count(), 2)

    def test_staff_invalid_create_keeps_database(self):
        self.client.force_login(self.staff)
        response = self.client.post('/program/new/', self.payload(venue=self.venue.pk))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Площадка занята')
        self.assertEqual(TimeSlot.objects.count(), 1)

    def test_staff_empty_post_errors(self):
        self.client.force_login(self.staff)
        response = self.client.post('/program/new/', {})
        self.assertTrue(response.context['form'].is_bound)
        self.assertTrue(response.context['form'].errors)

    def test_cancel_requires_post(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(f'/program/{self.slot.pk}/cancel/').status_code, 405)

    def test_cancel_changes_status(self):
        self.client.force_login(self.staff)
        self.client.post(f'/program/{self.slot.pk}/cancel/')
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, 'CANCELLED')

    def test_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        self.assertEqual(client.post('/program/new/', self.payload()).status_code, 403)

    @override_settings(DEBUG=False)
    def test_missing_record_404(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/program/99999/').status_code, 404)

    def test_csv_filtered(self):
        self.client.force_login(self.staff)
        response = self.client.get('/program/export/', {'q': 'Концерт'})
        content = response.content.decode('utf-8-sig')
        self.assertIn('Концерт', content)
        self.assertNotIn('Лекция', content)

    def test_availability(self):
        response = self.client.get('/program/available/', {
            'start': self.payload()['start'], 'end': self.payload()['end'], 'guests': 20})
        self.assertEqual(list(response.context['venues']), [self.other_venue])

    def test_select_related_avoids_n_plus_one(self):
        with CaptureQueriesContext(connection) as queries:
            titles = [(s.event.title, s.event.festival.name, s.venue.name)
                      for s in TimeSlot.objects.with_details()]
        self.assertEqual(len(queries), 1)
        self.assertEqual(len(titles), 1)

    def test_database_rejects_invalid_interval(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimeSlot.objects.create(event=self.event, venue=self.venue, start=self.end, end=self.start)

    def test_event_guests_update_protected(self):
        self.event.expected_guests = 101
        with self.assertRaises(ValidationError):
            self.event.full_clean()

    def test_venue_capacity_update_protected(self):
        self.venue.capacity = 50
        with self.assertRaises(ValidationError):
            self.venue.full_clean()

    def test_image_upload_valid(self):
        stream = BytesIO()
        Image.new('RGB', (16, 16), 'purple').save(stream, format='PNG')
        image = SimpleUploadedFile('scene.png', stream.getvalue(), content_type='image/png')
        form = VenueForm({'name': 'Сцена', 'capacity': 100, 'address': 'Москва', 'description': ''},
                         {'image': image}, instance=self.venue)
        self.assertTrue(form.is_valid(), form.errors)

    def test_fake_image_rejected(self):
        image = SimpleUploadedFile('scene.png', b'not-an-image', content_type='image/png')
        form = VenueForm({'name': 'Сцена', 'capacity': 100, 'address': 'Москва', 'description': ''},
                         {'image': image}, instance=self.venue)
        self.assertFalse(form.is_valid())
