from django.views.generic import CreateView
from django.urls import reverse_lazy
from .forms import CustomUserCreationForm # Ton formulaire personnalisé
from django.views.generic import UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import UserProfileForm
from django.shortcuts import redirect
from django.urls import reverse

class SignUpView(CreateView):
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('login')
    template_name = 'registration/signup.html'


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = None
    form_class = UserProfileForm
    template_name = 'users/profile_edit.html'

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        self.object = form.save()
        return redirect(reverse('profile_edit'))