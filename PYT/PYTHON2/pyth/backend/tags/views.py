from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from notes.models import Note

class NoteByTagListView(LoginRequiredMixin, ListView):
    model = Note
    template_name = 'notes/notes_list.html' # On réutilise le même template que NoteListView
    context_object_name = 'notes'

    def get_queryset(self):
        # On récupère le nom du tag depuis l'URL
        return Note.objects.filter(tags__name=self.kwargs['tag_name'], author=self.request.user)