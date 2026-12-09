from django.db import models
from django.utils import timezone
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.base_user import BaseUserManager


class MyUserManager(BaseUserManager):

    def create_user(self, identifier, name, password=None, **extra_fields):
        if not identifier:
            raise ValueError("Users must have an identifier.")

        if extra_fields.get("email"):
            extra_fields["email"] = self.normalize_email(extra_fields["email"])

        user = self.model(identifier=identifier, name=name, **extra_fields)

        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, identifier, name, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(identifier, name, password, **extra_fields)


class MyUser(AbstractBaseUser, PermissionsMixin):
    identifier = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=50)
    # required in forms; null kept so older local accounts without an email still load
    email = models.EmailField(null=True)
    bio = models.CharField(blank=True, max_length=300)
    birthday = models.DateField(blank=True, null=True)
    profileImage = models.ImageField(upload_to="profile_images/", blank=True)
    joinDate = models.DateField(default=timezone.localdate, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = MyUserManager()

    USERNAME_FIELD = "identifier"
    REQUIRED_FIELDS = ["name", "email"]

    def __str__(self):
        return self.name
