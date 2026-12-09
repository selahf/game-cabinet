
from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import CustomUserCreationForm


class SignUpView(CreateView):
    form_class = CustomUserCreationForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("collection:game_list")

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)

        messages.success(
            self.request,
            f"Welcome to Game Cabinet, {user.name}! "
            f"Your collection \"{form.cleaned_data['collection_name']}\" is ready.",
        )

        return redirect(self.success_url)
