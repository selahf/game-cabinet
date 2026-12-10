from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from .forms import CustomUserCreationForm
from .models import MyUser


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


class AccountManagementView(UpdateView):
    model = MyUser
    fields = ["name", "bio", "birthday", "profileImage", "email"]
    template_name = "registration/account_manage.html"
    success_url = reverse_lazy("collection:game_list")

    def get_object(self, queryset=None):
        return self.request.user
