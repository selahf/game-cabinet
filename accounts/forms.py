from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django.db import transaction
from collection.models import Collection
from .models import MyUser

User = MyUser


def clean_unique_email(email, instance=None):
    """Lowercase the email and reject it if another account already uses it."""
    email = email.strip().lower()

    existing = User.objects.filter(email__iexact=email)
    if instance is not None and instance.pk:
        existing = existing.exclude(pk=instance.pk)

    if existing.exists():
        raise forms.ValidationError("An account with this email already exists.")

    return email


class CustomUserCreationForm(UserCreationForm):

    # adds a field for a user's first collection during registration
    collection_name = forms.CharField(
        max_length=100,
        label="Name your first collection",
        help_text="You can create additional collections later!",
    )

    class Meta:
        model = User
        fields = ["identifier", "name", "email"]

    def clean_email(self):
        return clean_unique_email(self.cleaned_data["email"])

    def save(self, commit=True):
        user = super().save(commit=False)

        if commit:
            with transaction.atomic():
                user.save()

                Collection.objects.create(
                    user=user, name=self.cleaned_data["collection_name"]
                )

        return user
