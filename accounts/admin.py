from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import BaseUserCreationForm, UserChangeForm

from .forms import clean_unique_email
from .models import MyUser


class MyUserCreationForm(BaseUserCreationForm):
    class Meta:
        model = MyUser
        fields = ("identifier", "name", "email")

    def clean_email(self):
        return clean_unique_email(self.cleaned_data["email"])


class MyUserChangeForm(UserChangeForm):
    class Meta:
        model = MyUser
        fields = "__all__"

    def clean_email(self):
        return clean_unique_email(self.cleaned_data["email"], instance=self.instance)


@admin.register(MyUser)
class MyUserAdmin(UserAdmin):
    form = MyUserChangeForm
    add_form = MyUserCreationForm

    list_display = ("identifier", "name", "email", "is_active", "is_staff")
    list_filter = ("is_active", "is_staff", "is_superuser")
    search_fields = ("identifier", "name", "email")
    ordering = ("identifier",)
    filter_horizontal = ("groups", "user_permissions")

    fieldsets = (
        (None, {"fields": ("identifier", "password")}),
        ("Profile", {"fields": ("name", "email", "bio", "birthday", "profileImage", "joinDate")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Activity", {"fields": ("last_login",)}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("identifier", "name", "email", "password1", "password2"),
            },
        ),
    )
