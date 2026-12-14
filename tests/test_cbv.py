from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import resolve
from core.mixins import DataMixin
from core.views import HomePageView, AboutPageView
from program.forms import TimeSlotForm
from program.models import TimeSlot
from program.views import ProgramListView, TimeSlotDetailView, TimeSlotCreateView, TimeSlotUpdateView
from venues.views import VenueDetailView


class CBVTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from tests.test_project import ProjectTests
        ProjectTests.setUpTestData.__func__(cls)

    def setUp(self):
        self.client.force_login(self.staff)

    def payload(self, **changes):
        from tests.test_project import ProjectTests
        return ProjectTests.payload(self, **changes)

    def test_routes_use_class_views(self):
        cases = {'/': HomePageView, '/about/': AboutPageView, '/program/': ProgramListView,
                 '/program/1/': TimeSlotDetailView, '/program/new/': TimeSlotCreateView,
                 '/program/1/edit/': TimeSlotUpdateView, '/venues/stage/': VenueDetailView}
        for url, view in cases.items():
            with self.subTest(url=url):
                self.assertIs(resolve(url).func.view_class, view)

    def test_list_context_and_mixin_title(self):
        response = self.client.get('/program/')
        self.assertEqual(response.context['title'], 'Программа фестиваля')
        self.assertEqual(response.context['total_slots'], 1)
        self.assertEqual(response.context['active_count'], 1)
        self.assertEqual(response.context['paginator'].per_page, ProgramListView.paginate_by)
        self.assertContains(response, '<title>Программа фестиваля — Фест</title>', html=True)

    def test_title_override_has_visible_effect(self):
        with patch.object(ProgramListView, 'title_page', 'Показ ПР13'):
            response = self.client.get('/program/')
        self.assertContains(response, '<h1>Показ ПР13</h1>', html=True)
        self.assertContains(response, '<title>Показ ПР13 — Фест</title>', html=True)

    def test_empty_list_and_invalid_pages(self):
        response = self.client.get('/program/', {'q': 'Нет совпадений', 'page': '999'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].number, 1)
        self.assertContains(response, 'Мероприятия не найдены')
        self.assertEqual(self.client.get('/program/?page=bad').status_code, 200)

    def test_pagination_size_last_and_filter_query(self):
        for i in range(8):
            TimeSlot.objects.create(created_by=self.staff, event=self.other_event, venue=self.other_venue,
                                    start=self.start + timedelta(days=1, minutes=i),
                                    end=self.end + timedelta(days=1, minutes=i))
        with patch.object(ProgramListView, 'paginate_by', 6):
            response = self.client.get('/program/?q=Лекция&sort=-start&page=last')
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertTrue(response.context['is_paginated'])
        self.assertEqual(len(response.context['page_obj']), 2)
        self.assertIn('sort=-start', response.context['page_query'])
        self.assertNotIn('page=', response.context['page_query'])
        # querystring должен сохранить фильтр и сортировку в реальной ссылке назад.
        self.assertContains(response, '?q=%D0%9B%D0%B5%D0%BA%D1%86%D0%B8%D1%8F&amp;sort=-start&amp;page=1')
        with patch.object(ProgramListView, 'paginate_by', 3):
            response = self.client.get('/program/?q=Лекция')
        self.assertEqual(len(response.context['page_obj']), 3)

    def test_ordering_attribute_and_explicit_sort(self):
        later = TimeSlot.objects.create(created_by=self.staff, event=self.other_event, venue=self.other_venue,
                                        start=self.start + timedelta(days=1), end=self.end + timedelta(days=1))
        with patch.object(ProgramListView, 'ordering', ('-start', '-pk')):
            response = self.client.get('/program/')
            self.assertEqual(response.context['page_obj'][0].pk, later.pk)
            explicit = self.client.get('/program/?sort=start')
            self.assertEqual(explicit.context['page_obj'][0].pk, self.slot.pk)

    def test_cancelled_hidden_by_default_but_available_in_history(self):
        self.slot.status = TimeSlot.Status.CANCELLED
        self.slot.save(update_fields=['status'])
        self.assertEqual(self.client.get('/program/').context['total_slots'], 0)
        self.assertEqual(self.client.get('/program/?status=').context['total_slots'], 1)
        self.assertEqual(self.client.get('/program/?status=CANCELLED').context['total_slots'], 1)
        self.assertEqual(self.client.get(self.slot.get_absolute_url()).status_code, 200)

    def test_creator_is_server_user_and_not_form_input(self):
        self.client.force_login(self.staff)
        response = self.client.post('/program/new/', self.payload(created_by=self.viewer.pk))
        self.assertEqual(response.status_code, 302)
        created = TimeSlot.objects.exclude(pk=self.slot.pk).get()
        self.assertEqual(created.created_by, self.staff)
        self.assertNotIn('created_by', TimeSlotForm().fields)
        self.assertRedirects(response, created.get_absolute_url())

    def test_update_preserves_creator(self):
        self.slot.created_by = self.staff
        self.slot.save(update_fields=['created_by'])
        other_staff = get_user_model().objects.create_user('editor', is_staff=True)
        self.client.force_login(self.staff)
        payload = self.payload(event=self.event.pk, venue=self.venue.pk, created_by=other_staff.pk)
        response = self.client.post(f'/program/{self.slot.pk}/edit/', payload)
        self.assertEqual(response.status_code, 302)
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.created_by, self.staff)

    def test_form_initial_values_and_missing_update(self):
        self.client.force_login(self.staff)
        response = self.client.get(f'/program/new/?event={self.other_event.pk}')
        self.assertEqual(int(response.context['form'].initial['event']), self.other_event.pk)
        response = self.client.get(f'/program/{self.slot.pk}/edit/')
        self.assertEqual(response.context['form'].instance.pk, self.slot.pk)
        self.assertEqual(self.client.get('/program/999999/edit/').status_code, 404)

    def test_invalid_cbv_post_returns_bound_form_without_saving(self):
        self.client.force_login(self.staff)
        count = TimeSlot.objects.count()
        response = self.client.post('/program/new/', self.payload(venue=self.venue.pk))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].is_bound)
        self.assertIn('venue', response.context['form'].errors)
        self.assertEqual(TimeSlot.objects.count(), count)

    def test_mixin_context_has_no_cross_request_leak(self):
        response = self.client.get('/about/')
        self.assertEqual(response.context['title'], 'О проекте')
        response = self.client.get('/program/')
        self.assertEqual(response.context['title'], 'Программа фестиваля')
        self.assertFalse(any('page_description' in context for context in self.client.get('/').context))
        original = {'a': 1}
        DataMixin().get_mixin_context(original, a=2)
        self.assertEqual(original, {'a': 1})
