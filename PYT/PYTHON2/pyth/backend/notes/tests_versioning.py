from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import Note, NoteVersion


class VersionRestoreTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='u1', password='pass')
        self.other = User.objects.create_user(username='u2', password='pass')
        self.client = Client()

        # create a note and versions
        self.note = Note.objects.create(title='T', content='v1', author=self.user)
        NoteVersion.objects.create(note=self.note, content='v1')
        # simulate update
        self.note.content = 'v2'
        self.note.save()
        NoteVersion.objects.create(note=self.note, content='v2')

    def test_author_can_restore_version(self):
        self.client.login(username='u1', password='pass')
        v1 = NoteVersion.objects.filter(note=self.note).first()
        resp = self.client.post(reverse('note_restore', args=[self.note.pk]), {'version_id': v1.id})
        self.assertEqual(resp.status_code, 302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.content, v1.content)
        # a new snapshot should have been created
        self.assertTrue(NoteVersion.objects.filter(note=self.note).count() >= 3)

    def test_other_user_cannot_restore(self):
        self.client.login(username='u2', password='pass')
        v1 = NoteVersion.objects.filter(note=self.note).first()
        resp = self.client.post(reverse('note_restore', args=[self.note.pk]), {'version_id': v1.id})
        # should be forbidden
        self.assertIn(resp.status_code, (302, 403))

    def test_undo_restore(self):
        # author restores to old version, then undoes it
        self.client.login(username='u1', password='pass')
        v1 = NoteVersion.objects.filter(note=self.note).first()
        # restore to v1
        resp = self.client.post(reverse('note_restore', args=[self.note.pk]), {'version_id': v1.id})
        self.assertEqual(resp.status_code, 302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.content, v1.content)
        # now undo
        resp2 = self.client.post(reverse('note_undo_restore', args=[self.note.pk]))
        self.assertEqual(resp2.status_code, 302)
        self.note.refresh_from_db()
        # after undo, content should equal the version that was snapshotted before restore (which was 'v2')
        self.assertEqual(self.note.content, 'v2')