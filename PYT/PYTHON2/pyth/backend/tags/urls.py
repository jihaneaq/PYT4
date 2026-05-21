from django.urls import path
from .views import NoteByTagListView

urlpatterns = [
    path('<slug:tag_name>/', NoteByTagListView.as_view(), name='notes_by_tag'),
]
