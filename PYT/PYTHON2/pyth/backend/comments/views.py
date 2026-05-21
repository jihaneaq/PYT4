# comments/views.py
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .models import Comment
from notes.models import Note, note_has_permission

class AddCommentView(LoginRequiredMixin, CreateView):
    model = Comment
    fields = ['text']
    template_name = 'comments/add_comment.html'

    def dispatch(self, request, *args, **kwargs):
        note = get_object_or_404(Note, pk=self.kwargs['note_pk'])
        if not note_has_permission(note, request.user, 'comment'):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.author = self.request.user
        form.instance.note_id = self.kwargs['note_pk']
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['note_pk'] = self.kwargs['note_pk']
        return context

    def get_success_url(self):
        return reverse_lazy('note_detail', kwargs={'pk': self.kwargs['note_pk']})