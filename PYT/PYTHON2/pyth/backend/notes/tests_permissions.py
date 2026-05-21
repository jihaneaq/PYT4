from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import Note, NoteShare, Category, Folder


class SharingPermissionTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.author = User.objects.create_user(username='author', password='pass')
        self.viewer = User.objects.create_user(username='viewer', password='pass')
        self.editor = User.objects.create_user(username='editor', password='pass')
        self.commenter = User.objects.create_user(username='commenter', password='pass')
        self.other = User.objects.create_user(username='other', password='pass')
        self.client = Client()

        self.note = Note.objects.create(title='Shared note', content='Original', author=self.author)
        self.note.save()

        NoteShare.objects.create(note=self.note, user=self.viewer, permission='view')
        NoteShare.objects.create(note=self.note, user=self.editor, permission='edit')
        NoteShare.objects.create(note=self.note, user=self.commenter, permission='comment')

    def test_author_can_share_note(self):
        self.client.login(username='author', password='pass')
        resp = self.client.post(reverse('note_share', args=[self.note.pk]), {
            'username': 'other',
            'permission': 'view',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(NoteShare.objects.filter(note=self.note, user__username='other', permission='view').exists())

    def test_non_author_cannot_share_note(self):
        self.client.login(username='viewer', password='pass')
        resp = self.client.post(reverse('note_share', args=[self.note.pk]), {
            'username': 'other',
            'permission': 'view',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(NoteShare.objects.filter(note=self.note, user=self.other).exists())

    def test_view_shared_note(self):
        self.client.login(username='viewer', password='pass')
        resp = self.client.get(reverse('note_detail', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 200)

    def test_edit_shared_note_with_edit_permission(self):
        self.client.login(username='editor', password='pass')
        resp = self.client.get(reverse('note_edit', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 200)

        resp2 = self.client.post(reverse('note_edit', args=[self.note.pk]), {
            'title': 'Shared note',
            'content': 'Edited content',
            'folder': '',
            'category': '',
        })
        self.assertEqual(resp2.status_code, 302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.content, 'Edited content')

    def test_viewer_cannot_edit_shared_note(self):
        self.client.login(username='viewer', password='pass')
        resp = self.client.get(reverse('note_edit', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_commenter_can_view_but_not_edit(self):
        self.client.login(username='commenter', password='pass')
        resp = self.client.get(reverse('note_detail', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 200)

        resp2 = self.client.get(reverse('note_edit', args=[self.note.pk]))
        self.assertEqual(resp2.status_code, 403)

    def test_shared_note_visible_in_list(self):
        self.client.login(username='viewer', password='pass')
        resp = self.client.get(reverse('note_list'))
        self.assertContains(resp, 'Shared note')

    def test_non_shared_user_cannot_view(self):
        self.client.login(username='other', password='pass')
        resp = self.client.get(reverse('note_detail', args=[self.note.pk]))
        self.assertEqual(resp.status_code, 404)
