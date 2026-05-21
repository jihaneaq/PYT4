from django.urls import path
from .views import AddCommentView

urlpatterns = [
    path('note/<int:note_pk>/add/', AddCommentView.as_view(), name='add_comment'),
]
