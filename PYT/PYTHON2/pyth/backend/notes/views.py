from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied

from .models import Note, NoteVersion, Folder, NoteShare, note_has_permission, Category
from tags.models import Tag

# 1. Lister les notes (Comme la liste des produits)
class NoteListView(LoginRequiredMixin, ListView):
    model = Note
    template_name = 'notes/notes_list.html'
    context_object_name = 'notes'

    def get_queryset(self):
        # Include notes the user authored or that were shared with them
        queryset = Note.objects.filter(Q(author=self.request.user) | Q(shares__user=self.request.user)).distinct()
        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) | Q(content__icontains=query)
            )
        # Filter by folder
        folder = self.request.GET.get('folder')
        if folder:
            queryset = queryset.filter(folder_id=folder)
        # Filter by category
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category_id=category)
        return queryset

class NoteCreateView(LoginRequiredMixin, CreateView):
    model = Note
    fields = ['title', 'content', 'folder', 'category', 'tags']
    template_name = 'notes/note_form.html'

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Show only folders belonging to the current user
        form.fields['folder'].queryset = Folder.objects.filter(author=self.request.user)
        # Categories: user categories
        form.fields['category'].queryset = Category.objects.filter(author=self.request.user)
        # Tags: show all existing tags
        form.fields['tags'].queryset = Tag.objects.all()
        return form

    def form_valid(self, form):
        form.instance.author = self.request.user
        # Check for a new folder name submitted
        new_folder_name = self.request.POST.get('new_folder', '').strip()
        if new_folder_name and not form.cleaned_data.get('folder'):
            folder = Folder.objects.create(name=new_folder_name, author=self.request.user)
            form.instance.folder = folder
        # new category
        new_category_name = self.request.POST.get('new_category', '').strip()
        if new_category_name and not form.cleaned_data.get('category'):
            category = Category.objects.create(name=new_category_name, author=self.request.user)
            form.instance.category = category

        response = super().form_valid(form)

        # Handle new tags (comma-separated)
        new_tags = self.request.POST.get('new_tags', '').strip()
        if new_tags:
            names = [n.strip() for n in new_tags.split(',') if n.strip()]
            for name in names:
                tag, _ = Tag.objects.get_or_create(name=name)
                self.object.tags.add(tag)

        NoteVersion.objects.create(note=self.object, content=self.object.content)
        return response

    def get_success_url(self):
        return reverse_lazy('note_detail', kwargs={'pk': self.object.pk})

# 2. Voir le contenu d'une note (Comme le détail d'un produit)
class NoteDetailView(LoginRequiredMixin, DetailView):
    model = Note
    template_name = 'notes/note_detail.html'
    context_object_name = 'note'

    def get_queryset(self):
        # Allow access if authored or shared
        return Note.objects.filter(Q(author=self.request.user) | Q(shares__user=self.request.user)).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        note = self.get_object()
        context['can_edit'] = note_has_permission(note, self.request.user, 'edit')
        context['can_comment'] = note_has_permission(note, self.request.user, 'comment')
        context['is_author'] = (note.author == self.request.user)
        context['comments'] = note.comment_set.all().order_by('created_at')
        return context


class NoteUpdateView(LoginRequiredMixin, UpdateView):
    model = Note
    fields = ['title', 'content', 'folder', 'category', 'tags']
    template_name = 'notes/note_form.html'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if not note_has_permission(obj, self.request.user, 'edit'):
            raise PermissionDenied
        return obj

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['folder'].queryset = Folder.objects.filter(author=self.request.user)
        form.fields['category'].queryset = Category.objects.filter(author=self.request.user)
        form.fields['tags'].queryset = Tag.objects.all()
        return form

    def form_valid(self, form):
        response = super().form_valid(form)
        NoteVersion.objects.create(note=self.object, content=self.object.content)
        return response

    def get_success_url(self):
        return reverse_lazy('note_detail', kwargs={'pk': self.object.pk})


class NoteDeleteView(LoginRequiredMixin, DeleteView):
    model = Note
    template_name = 'notes/note_confirm_delete.html'
    success_url = reverse_lazy('note_list')

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Only author can delete
        if obj.author != self.request.user:
            raise PermissionDenied
        return obj


def share_note_view(request, pk):
    if request.method != 'POST':
        return redirect('note_detail', pk=pk)

    note = get_object_or_404(Note, pk=pk)
    if note.author != request.user:
        messages.error(request, "Seul l'auteur peut partager cette note.")
        return redirect('note_detail', pk=pk)

    action = request.POST.get('action', 'share')
    username = request.POST.get('username', '').strip()
    permission = request.POST.get('permission', 'view')
    User = get_user_model()
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        messages.error(request, "Utilisateur introuvable.")
        return redirect('note_detail', pk=pk)

    if user == request.user:
        messages.error(request, "Vous êtes déjà l'auteur de la note.")
        return redirect('note_detail', pk=pk)

    if action == 'remove':
        NoteShare.objects.filter(note=note, user=user).delete()
        messages.success(request, f"{user.username} supprimé des collaborateurs.")
    else:
        share, created = NoteShare.objects.update_or_create(note=note, user=user, defaults={'permission': permission})
        if created:
            messages.success(request, f"Note partagée avec {user.username} ({permission}).")
        else:
            messages.success(request, f"Permissions mises à jour pour {user.username} ({permission}).")
    return redirect('note_detail', pk=pk)


def restore_version_view(request, pk):
    if request.method != 'POST':
        return redirect('note_detail', pk=pk)

    note = get_object_or_404(Note, pk=pk)
    # Only allow authors or users with edit permission
    if not note_has_permission(note, request.user, 'edit'):
        raise PermissionDenied

    version_id = request.POST.get('version_id')
    try:
        version = NoteVersion.objects.get(id=version_id, note=note)
    except NoteVersion.DoesNotExist:
        messages.error(request, "Version introuvable.")
        return redirect('note_detail', pk=pk)

    # create a snapshot of current content before restoring
    NoteVersion.objects.create(note=note, content=note.content)
    note.content = version.content
    note.save()
    messages.success(request, "Version restaurée.")
    return redirect('note_detail', pk=pk)


def undo_restore_view(request, pk):
    if request.method != 'POST':
        return redirect('note_detail', pk=pk)

    note = get_object_or_404(Note, pk=pk)
    if not note_has_permission(note, request.user, 'edit'):
        raise PermissionDenied

    # find the most recent saved version and restore it
    last_version = NoteVersion.objects.filter(note=note).order_by('-created_at').first()
    if not last_version:
        messages.error(request, "Aucune version disponible pour annuler.")
        return redirect('note_detail', pk=pk)

    # create a snapshot of current content before undo
    NoteVersion.objects.create(note=note, content=note.content)
    note.content = last_version.content
    note.save()
    messages.success(request, "Annulation effectuée.")
    return redirect('note_detail', pk=pk)

class CompareVersionsView(LoginRequiredMixin, DetailView):
    model = Note
    template_name = 'notes/compare.html'
    context_object_name = 'note'

    def get_queryset(self):
        return Note.objects.filter(author=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        version_id = self.request.GET.get('v')
        if version_id:
            context['old_version'] = NoteVersion.objects.get(id=version_id)
        return context


# Categories CRUD
class CategoryListView(LoginRequiredMixin, ListView):
    model = Category
    template_name = 'notes/category_list.html'
    context_object_name = 'categories'

    def get_queryset(self):
        return Category.objects.filter(author=self.request.user)


class CategoryCreateView(LoginRequiredMixin, CreateView):
    model = Category
    fields = ['name']
    template_name = 'notes/category_form.html'
    success_url = reverse_lazy('category_list')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class CategoryUpdateView(LoginRequiredMixin, UpdateView):
    model = Category
    fields = ['name']
    template_name = 'notes/category_form.html'
    success_url = reverse_lazy('category_list')

    def get_queryset(self):
        return Category.objects.filter(author=self.request.user)


class CategoryDeleteView(LoginRequiredMixin, DeleteView):
    model = Category
    template_name = 'notes/category_confirm_delete.html'
    success_url = reverse_lazy('category_list')

    def get_queryset(self):
        return Category.objects.filter(author=self.request.user)


# Folders CRUD
class FolderListView(LoginRequiredMixin, ListView):
    model = Folder
    template_name = 'notes/folder_list.html'
    context_object_name = 'folders'

    def get_queryset(self):
        return Folder.objects.filter(author=self.request.user)


class FolderCreateView(LoginRequiredMixin, CreateView):
    model = Folder
    fields = ['name']
    template_name = 'notes/folder_form.html'
    success_url = reverse_lazy('folder_list')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class FolderUpdateView(LoginRequiredMixin, UpdateView):
    model = Folder
    fields = ['name']
    template_name = 'notes/folder_form.html'
    success_url = reverse_lazy('folder_list')

    def get_queryset(self):
        return Folder.objects.filter(author=self.request.user)


class FolderDeleteView(LoginRequiredMixin, DeleteView):
    model = Folder
    template_name = 'notes/folder_confirm_delete.html'
    success_url = reverse_lazy('folder_list')

    def get_queryset(self):
        return Folder.objects.filter(author=self.request.user)