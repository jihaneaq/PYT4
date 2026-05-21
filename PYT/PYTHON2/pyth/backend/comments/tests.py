from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from notes.models import Note, NoteShare
from .models import Comment


class CommentPermissionTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.author = User.objects.create_user(username='author', password='pass')
        self.viewer = User.objects.create_user(username='viewer', password='pass')
        self.commenter = User.objects.create_user(username='commenter', password='pass')
        self.client = Client()

        self.note = Note.objects.create(title='Commented note', content='Original', author=self.author)
        NoteShare.objects.create(note=self.note, user=self.viewer, permission='view')
        NoteShare.objects.create(note=self.note, user=self.commenter, permission='comment')

    def test_author_can_add_comment(self):
        self.client.login(username='author', password='pass')
        response = self.client.post(reverse('add_comment', args=[self.note.pk]), {
            'text': 'Author comment',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Comment.objects.filter(note=self.note, author=self.author, text='Author comment').exists())

    def test_commenter_can_add_comment(self):
        self.client.login(username='commenter', password='pass')
        response = self.client.post(reverse('add_comment', args=[self.note.pk]), {
            'text': 'Commenter comment',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Comment.objects.filter(note=self.note, author=self.commenter, text='Commenter comment').exists())

    def test_viewer_cannot_add_comment(self):
        self.client.login(username='viewer', password='pass')
        response = self.client.post(reverse('add_comment', args=[self.note.pk]), {
            'text': 'Viewer comment',
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Comment.objects.filter(note=self.note, author=self.viewer).exists())

    def test_comment_listed_in_note_detail(self):
        Comment.objects.create(note=self.note, author=self.author, text='Existing comment')
        self.client.login(username='viewer', password='pass')
        response = self.client.get(reverse('note_detail', args=[self.note.pk]))
        self.assertContains(response, 'Existing comment')
        self.assertContains(response, 'author')
