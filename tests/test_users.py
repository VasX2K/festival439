from pathlib import Path
from tempfile import TemporaryDirectory
from email import message_from_bytes
import re

from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.test import TestCase
from program.models import TimeSlot
from users.models import User


class AccountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from tests.test_project import ProjectTests
        ProjectTests.setUpTestData.__func__(cls)

    def test_guest(self):
        for url in ('/program/', '/program/new/', '/accounts/profile/', '/program/export/',
                    '/program/1/', '/program/1/edit/', '/program/1/cancel/'):
            self.assertRedirects(self.client.get(url), '/accounts/login/?next=' + url)
        for url in ('/', '/statistics/', '/venues/'):
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_registration_login_profile_logout(self):
        data = dict(username='alex', email='alex@example.org', name='Алексей',
                    password1='Orchestra-825', password2='Orchestra-825')
        url = '/accounts/register/'
        self.assertTrue(self.client.post(url, dict(data, password2='bad')).context['form'].errors)
        self.assertRedirects(self.client.post(url, data), url + 'done/')
        self.assertTrue(self.client.post(url, dict(data, username='more')).context['form'].errors)
        failed = self.client.post('/accounts/login/', {'username': 'alex', 'password': 'bad'})
        self.assertEqual(failed.status_code, 200)
        result = self.client.post('/accounts/login/', {'username': 'alex', 'password': data['password1']})
        self.assertRedirects(result, '/')
        result = self.client.post('/accounts/profile/', dict(username='forged', name='Алекс',
                                                             email='new@example.org', is_staff=True))
        self.assertRedirects(result, '/accounts/profile/')
        user = User.objects.get(username='alex')
        self.assertEqual((user.name, user.email, user.is_staff), ('Алекс', 'new@example.org', False))
        self.assertEqual(self.client.get('/accounts/logout/').status_code, 405)
        self.assertRedirects(self.client.post('/accounts/logout/'), '/')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_change_password(self):
        self.client.force_login(self.viewer)
        data = dict(old_password='test-password', new_password1='Guitar#7295', new_password2='Guitar#7295')
        self.assertRedirects(self.client.post('/accounts/password_change/', data), '/accounts/password_change/done/')
        self.assertEqual(self.client.get('/accounts/profile/').status_code, 200)
        self.viewer.refresh_from_db()
        self.assertTrue(self.viewer.check_password(data['new_password1']))

    def test_file_reset_and_reuse(self):
        self.viewer.email = 'viewer@example.org'
        self.viewer.save()
        url = '/accounts/password_reset/'
        with TemporaryDirectory() as folder, self.settings(
                EMAIL_BACKEND='django.core.mail.backends.filebased.EmailBackend', EMAIL_FILE_PATH=folder):
            self.assertRedirects(self.client.post(url, {'email': 'unknown@example.org'}), url + 'done/')
            self.assertFalse(list(Path(folder).iterdir()))
            self.assertRedirects(self.client.post(url, {'email': self.viewer.email}), url + 'done/')
            msg = message_from_bytes(next(Path(folder).iterdir()).read_bytes())
            text = msg.get_payload(decode=True).decode()
            link = re.search(r'http://testserver(/accounts/reset/[^\s]+)', text)[1]
            form_url = self.client.get(link).url
            data = dict(new_password1='Orchestra-825', new_password2='Orchestra-825')
            self.assertRedirects(self.client.post(form_url, data), '/accounts/reset/done/')
            self.assertFalse(self.client.get(link).context['validlink'])
            self.assertTrue(self.client.login(username='viewer', password='Orchestra-825'))

    def test_private_program(self):
        self.client.force_login(self.viewer)
        url = self.slot.get_absolute_url()
        self.assertEqual(self.client.get('/program/?status=').context['total_slots'], 0)
        self.assertEqual(len(self.client.get('/program/export/').content.splitlines()), 1)
        for path in (url, url + 'edit/'):
            self.assertEqual(self.client.get(path).status_code, 404)
        for path in ('edit/', 'cancel/'):
            self.assertEqual(self.client.post(url + path).status_code, 404)
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, TimeSlot.Status.ACTIVE)

    def test_rights(self):
        user = self.viewer
        call_command('setup_roles', username=user.username)
        self.client.force_login(user)
        self.assertContains(self.client.get('/'), 'Менеджер')
        self.assertTrue(User.objects.get(pk=user.pk).has_perm('program.cancel_timeslot'))
        user.groups.clear()
        self.assertNotContains(self.client.get('/'), 'Менеджер')
        perm = Permission.objects.get(codename='change_timeslot')
        user.user_permissions.add(perm)
        self.assertTrue(User.objects.get(pk=user.pk).has_perm('program.change_timeslot'))
        user.user_permissions.remove(perm)
        self.assertFalse(User.objects.get(pk=user.pk).has_perm('program.change_timeslot'))
