from django.urls import path
from .views import (
    NoteListView, NoteDetailView, NoteCreateView, CompareVersionsView,
    share_note_view, NoteUpdateView, NoteDeleteView,
    restore_version_view,
    undo_restore_view,
    CategoryListView, CategoryCreateView, CategoryUpdateView, CategoryDeleteView,
    FolderListView, FolderCreateView, FolderUpdateView, FolderDeleteView,
)

urlpatterns = [
    path('', NoteListView.as_view(), name='note_list'),
    path('create/', NoteCreateView.as_view(), name='note_create'),
    path('<int:pk>/', NoteDetailView.as_view(), name='note_detail'),
    path('<int:pk>/edit/', NoteUpdateView.as_view(), name='note_edit'),
    path('<int:pk>/delete/', NoteDeleteView.as_view(), name='note_delete'),
    path('<int:pk>/compare/', CompareVersionsView.as_view(), name='note_compare'),
    path('<int:pk>/share/', share_note_view, name='note_share'),
    path('<int:pk>/restore/', restore_version_view, name='note_restore'),
    path('<int:pk>/undo_restore/', undo_restore_view, name='note_undo_restore'),
    # Category CRUD
    path('categories/', CategoryListView.as_view(), name='category_list'),
    path('categories/create/', CategoryCreateView.as_view(), name='category_create'),
    path('categories/<int:pk>/edit/', CategoryUpdateView.as_view(), name='category_edit'),
    path('categories/<int:pk>/delete/', CategoryDeleteView.as_view(), name='category_delete'),
    # Folder CRUD
    path('folders/', FolderListView.as_view(), name='folder_list'),
    path('folders/create/', FolderCreateView.as_view(), name='folder_create'),
    path('folders/<int:pk>/edit/', FolderUpdateView.as_view(), name='folder_edit'),
    path('folders/<int:pk>/delete/', FolderDeleteView.as_view(), name='folder_delete'),
]
