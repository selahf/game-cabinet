import os
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages, SUCCESS
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from collection.models import Collection

User = get_user_model()


class SignUpViewTests(TestCase):
    def signup_data(self, **overrides):
        data = {
            "identifier": "newplayer",
            "name": "New Player",
            "email": "newplayer@example.com",
            "password1": "BoardGames-2026!",
            "password2": "BoardGames-2026!",
            "collection_name": "Family House",
        }
        data.update(overrides)
        return data

    def test_signup_page_loads(self):
        response = self.client.get(reverse("signup"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/signup.html")

    def test_signup_creates_user_and_first_collection(self):
        self.client.post(reverse("signup"), self.signup_data())

        user = User.objects.get(identifier="newplayer")
        self.assertEqual(user.name, "New Player")
        self.assertTrue(user.check_password("BoardGames-2026!"))

        # the first collection should be created and owned by the new user
        self.assertTrue(
            Collection.objects.filter(user=user, name="Family House").exists()
        )

    def test_signup_logs_user_in_and_redirects_to_collection(self):
        response = self.client.post(reverse("signup"), self.signup_data())

        self.assertRedirects(response, reverse("collection:game_list"))

        # the session should belong to the newly created user
        user = User.objects.get(identifier="newplayer")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_signup_shows_welcome_message(self):
        response = self.client.post(reverse("signup"), self.signup_data())

        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(len(message_list), 1)
        self.assertEqual(message_list[0].level, SUCCESS)
        self.assertIn("New Player", str(message_list[0]))
        self.assertIn("Family House", str(message_list[0]))

    def test_invalid_signup_does_not_create_user_or_log_in(self):
        response = self.client.post(
            reverse("signup"),
            self.signup_data(password2="DifferentPassword-99!"),
        )

        # the form should be shown again with errors
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(identifier="newplayer").exists())
        self.assertFalse(Collection.objects.exists())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_duplicate_identifier_is_rejected(self):
        self.client.post(reverse("signup"), self.signup_data())
        self.client.logout()

        response = self.client.post(
            reverse("signup"),
            self.signup_data(
                name="Someone Else",
                email="someone.else@example.com",
                collection_name="Dorm",
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(identifier="newplayer").count(), 1)
        self.assertFalse(Collection.objects.filter(name="Dorm").exists())

    def test_email_is_required(self):
        response = self.client.post(reverse("signup"), self.signup_data(email=""))

        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertFalse(User.objects.filter(identifier="newplayer").exists())

    def test_duplicate_email_is_rejected_ignoring_case(self):
        self.client.post(reverse("signup"), self.signup_data())
        self.client.logout()

        response = self.client.post(
            reverse("signup"),
            self.signup_data(
                identifier="secondaccount",
                email="NewPlayer@Example.com",
                collection_name="Dorm",
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertFalse(User.objects.filter(identifier="secondaccount").exists())

    def test_signup_saves_email_in_lowercase(self):
        self.client.post(
            reverse("signup"), self.signup_data(email="NewPlayer@Example.COM")
        )

        user = User.objects.get(identifier="newplayer")
        self.assertEqual(user.email, "newplayer@example.com")

    def test_signup_sets_join_date(self):
        self.client.post(reverse("signup"), self.signup_data())

        user = User.objects.get(identifier="newplayer")
        self.assertEqual(user.joinDate, timezone.localdate())


class NavigationTests(TestCase):
    def test_logged_in_nav_links(self):
        user = User.objects.create_user(
            identifier="player", name="Player", password="PlayerPass-2026!"
        )
        self.client.force_login(user)

        response = self.client.get(reverse("collection:home"))

        self.assertContains(response, reverse("collection:game_list"))
        self.assertContains(response, reverse("password_change"))
        self.assertContains(response, reverse("logout"))

    def test_login_page_links_to_reset_and_signup(self):
        response = self.client.get(reverse("login"))

        self.assertContains(response, reverse("password_reset"))
        self.assertContains(response, reverse("signup"))
        self.assertContains(response, "<title>Log In | Game Cabinet</title>", html=True)


class AdminAccessTests(TestCase):
    def test_create_superuser_sets_admin_flags(self):
        admin = User.objects.create_superuser(
            identifier="admin", name="Admin", password="AdminPass-2026!"
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password("AdminPass-2026!"))

    def test_regular_user_is_not_staff(self):
        user = User.objects.create_user(
            identifier="player", name="Player", password="PlayerPass-2026!"
        )

        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_createsuperuser_command_works(self):
        with patch.dict(os.environ, {"DJANGO_SUPERUSER_PASSWORD": "AdminPass-2026!"}):
            call_command(
                "createsuperuser",
                "--noinput",
                "--identifier=admin",
                "--name=Admin",
                "--email=admin@example.com",
                stdout=StringIO(),
            )

        admin = User.objects.get(identifier="admin")
        self.assertTrue(admin.is_superuser)

    def test_superuser_can_open_admin(self):
        admin = User.objects.create_superuser(
            identifier="admin", name="Admin", password="AdminPass-2026!"
        )
        self.client.force_login(admin)

        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)

    def test_regular_user_cannot_open_admin(self):
        user = User.objects.create_user(
            identifier="player", name="Player", password="PlayerPass-2026!"
        )
        self.client.force_login(user)

        response = self.client.get(reverse("admin:index"))

        # non-staff users are sent to the admin login page
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response.url)
