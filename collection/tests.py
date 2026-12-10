from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages, SUCCESS, ERROR
from django.urls import reverse
from django.http import HttpResponse
from unittest.mock import patch

from catalogue.models import Game
from .models import Collection, CollectionItem

User = get_user_model()


class CollectionViewTests(TestCase):
    def setUp(self):
        self.user = User(identifier="testuser", name="Test User")
        self.user.set_password("testpassword")
        self.user.save()

        self.other_user = User(identifier="otheruser", name="Other User")
        self.other_user.set_password("otherpassword")
        self.other_user.save()

        self.collection = Collection.objects.create(user=self.user, name="Family House")

        self.other_collection = Collection.objects.create(
            user=self.other_user, name="College Apartment"
        )

        self.client.force_login(self.user)

    def create_game(self, name="Catan", creator=None):
        """
        Create a game in the catalogue.
        """
        if creator is None:
            creator = self.user

        return Game.objects.create(name=name, created_by=creator)

    def create_collection_item(self, collection=None, game=None):
        """
        Add a game to a collection.
        """
        if collection is None:
            collection = self.collection

        if game is None:
            game = self.create_game()

        return CollectionItem.objects.create(collection=collection, item=game)

    def test_game_create_success(self):
        response = self.client.post(
            reverse("collection:game_create"),
            data={"name": "Catan", "collection": self.collection.pk},
        )

        # the view should redirect to the game list
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("collection:game_list"))

        # the game should exist in the catalogue
        game = Game.objects.get(name="Catan")
        self.assertEqual(game.created_by, self.user)

        # the game should be associated with the correct collection
        collection_item = CollectionItem.objects.get(item=game)
        self.assertEqual(collection_item.collection, self.collection)

        # a success message should be generated
        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(len(message_list), 1)
        self.assertEqual(message_list[0].level, SUCCESS)
        self.assertIn("Catan", str(message_list[0]))

    def test_game_create_invalid_form(self):
        with patch("collection.views.render", return_value=HttpResponse()):
            response = self.client.post(reverse("collection:game_create"), data={})

        # the form should be rendered again rather than redirected
        self.assertEqual(response.status_code, 200)

        # no game or collection item should have been created
        self.assertEqual(Game.objects.count(), 0)
        self.assertEqual(CollectionItem.objects.count(), 0)

        # an error message should be generated
        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(len(message_list), 1)
        self.assertEqual(message_list[0].level, ERROR)

    def test_collection_item_edit_success(self):
        game = self.create_game()
        collection_item = self.create_collection_item(game=game)

        response = self.client.post(
            reverse(
                "collection:game_edit",
                kwargs={"collection_item_id": collection_item.pk},
            ),
            data={
                "name": "Catan",
                "collection": self.collection.pk,
                "family_favorite": "on",
                "notes": "We love playing this game!",
            },
        )

        # the view should redirect to the game list
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("collection:game_list"))

        # refresh the object to retrieve its updated database values
        collection_item.refresh_from_db()

        self.assertTrue(collection_item.family_favorite)
        self.assertEqual(collection_item.notes, "We love playing this game!")

        # a success message should be generated
        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(message_list[0].level, SUCCESS)

    def test_user_cannot_edit_another_users_collection_item(self):
        game = self.create_game(creator=self.other_user)

        other_item = self.create_collection_item(
            collection=self.other_collection, game=game
        )

        response = self.client.post(
            reverse(
                "collection:game_edit", kwargs={"collection_item_id": other_item.pk}
            ),
            data={
                "family_favorite": "on",
                "notes": "Trying to edit someone else's game.",
            },
        )

        # the user should receive a 403 response
        self.assertEqual(response.status_code, 403)

        # the other user's collection item should remain unchanged
        other_item.refresh_from_db()

        self.assertFalse(other_item.family_favorite)
        self.assertEqual(other_item.notes, "")

    def test_collection_item_delete_success(self):
        game = self.create_game()
        collection_item = self.create_collection_item(game=game)

        response = self.client.post(
            reverse(
                "collection:game_confirm_delete",
                kwargs={"collection_item_id": collection_item.pk},
            )
        )

        # the view should redirect to the game list
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("collection:game_list"))

        # the collection item should be deleted
        self.assertFalse(CollectionItem.objects.filter(pk=collection_item.pk).exists())

        # the underlying catalogue game should still exist
        self.assertTrue(Game.objects.filter(pk=game.pk).exists())

        # a success message should be generated
        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(message_list[0].level, SUCCESS)
        self.assertIn("Catan", str(message_list[0]))

    def test_user_cannot_delete_another_users_collection_item(self):
        game = self.create_game(creator=self.other_user)

        other_item = self.create_collection_item(
            collection=self.other_collection, game=game
        )

        response = self.client.post(
            reverse(
                "collection:game_confirm_delete",
                kwargs={"collection_item_id": other_item.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

        # the collection item should still exist
        self.assertTrue(CollectionItem.objects.filter(pk=other_item.pk).exists())

        # the catalogue game should still exist
        self.assertTrue(Game.objects.filter(pk=game.pk).exists())

    def test_collection_item_delete_requires_post(self):
        game = self.create_game()
        collection_item = self.create_collection_item(game=game)

        response = self.client.get(
            reverse(
                "collection:game_confirm_delete",
                kwargs={"collection_item_id": collection_item.pk},
            )
        )

        # get requests should show the confirmation page instead of deleting
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "collection/game_confirm_delete.html")

        # the collection item should still exist
        self.assertTrue(CollectionItem.objects.filter(pk=collection_item.pk).exists())

    def test_game_management_views_require_login(self):
        game = self.create_game()
        collection_item = self.create_collection_item(game=game)

        # log out the test user
        self.client.logout()

        urls_and_methods = [
            (reverse("collection:game_list"), "get"),
            (reverse("collection:game_create"), "get"),
            (
                reverse(
                    "collection:game_edit",
                    kwargs={"collection_item_id": collection_item.pk},
                ),
                "get",
            ),
            (
                reverse(
                    "collection:game_confirm_delete",
                    kwargs={"collection_item_id": collection_item.pk},
                ),
                "post",
            ),
            (
                reverse(
                    "collection:game_detail",
                    kwargs={"collection_item_id": collection_item.pk},
                ),
                "get",
            ),
        ]

        for url, method in urls_and_methods:
            with self.subTest(url=url, method=method):
                response = getattr(self.client, method)(url)
                self.assertEqual(response.status_code, 302)

    def test_game_create_rejects_another_users_collection(self):
        response = self.client.post(
            reverse("collection:game_create"),
            {
                "name": "Unauthorized Game",
                "collection": self.other_collection.pk,
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(Game.objects.filter(name="Unauthorized Game").exists())

        self.assertFalse(
            CollectionItem.objects.filter(collection=self.other_collection).exists()
        )

    def test_game_detail_shows_own_game(self):
        game = self.create_game()
        collection_item = self.create_collection_item(game=game)
        collection_item.notes = "Great for family night."
        collection_item.save()

        response = self.client.get(
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "collection/game_detail.html")
        self.assertContains(response, "Catan")
        self.assertContains(response, "Family House")
        self.assertContains(response, "Great for family night.")

    def test_game_detail_shows_description_for_hand_added_game(self):
        game = self.create_game()
        game.description = "Our homemade version with extra rules."
        game.save()
        collection_item = self.create_collection_item(game=game)

        response = self.client.get(
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk}
            )
        )

        self.assertContains(response, "Our homemade version with extra rules.")

    def test_game_detail_hides_description_for_catalogue_game(self):
        game = Game.objects.create(
            name="Die Macher",
            description="die macher game seven sequential political race",
            bgg_id=1
        )
        collection_item = self.create_collection_item(game=game)

        response = self.client.get(
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk}
            )
        )

        self.assertNotContains(response, "sequential political race")

    def test_game_detail_shows_unknown_for_blank_fields(self):
        collection_item = self.create_collection_item()

        response = self.client.get(
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk}
            )
        )

        self.assertContains(response, "Unknown")
        self.assertNotContains(response, "Not specified")

    def test_game_detail_shows_image_link(self):
        game = self.create_game()
        game.image_url = "https://example.com/our-copy.jpg"
        game.save()
        collection_item = self.create_collection_item(game=game)

        response = self.client.get(
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk}
            )
        )

        self.assertContains(response, 'src="https://example.com/our-copy.jpg"')

    def test_game_detail_shows_uploaded_image(self):
        game = self.create_game()
        game.image = "catalogue_images/our-copy.png"
        game.save()
        collection_item = self.create_collection_item(game=game)

        response = self.client.get(
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk}
            )
        )

        self.assertContains(response, 'src="/media/catalogue_images/our-copy.png"')

    def test_game_detail_without_image_shows_no_image(self):
        collection_item = self.create_collection_item()

        response = self.client.get(
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk}
            )
        )

        self.assertNotContains(response, "<img")

    def test_user_cannot_view_another_users_game_detail(self):
        game = self.create_game(creator=self.other_user)
        other_item = self.create_collection_item(
            collection=self.other_collection, game=game
        )

        response = self.client.get(
            reverse(
                "collection:game_detail", kwargs={"collection_item_id": other_item.pk}
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_game_detail_missing_item_returns_404(self):
        response = self.client.get(
            reverse("collection:game_detail", kwargs={"collection_item_id": 9999})
        )

        self.assertEqual(response.status_code, 404)

    def test_game_list_links_to_game_detail(self):
        collection_item = self.create_collection_item()

        response = self.client.get(reverse("collection:game_list"))

        self.assertContains(
            response,
            reverse(
                "collection:game_detail",
                kwargs={"collection_item_id": collection_item.pk},
            ),
        )

    def test_game_list_shows_only_own_games(self):
        self.create_collection_item(game=self.create_game(name="Catan"))
        self.create_collection_item(
            collection=self.other_collection,
            game=self.create_game(name="Ticket to Ride", creator=self.other_user),
        )

        response = self.client.get(reverse("collection:game_list"))

        self.assertContains(response, "Catan")
        self.assertNotContains(response, "Ticket to Ride")

    def create_catalogue_game(self, name="Gloomhaven", bgg_id=174430):
        return Game.objects.create(name=name, bgg_id=bgg_id, min_players=1, max_players=4)

    def test_add_catalogue_game_to_collection(self):
        game = self.create_catalogue_game()

        response = self.client.post(
            reverse("collection:add_from_catalogue", kwargs={"game_id": game.pk}),
            {"collection": self.collection.pk},
        )

        self.assertRedirects(response, reverse("collection:game_list"))
        self.assertTrue(
            CollectionItem.objects.filter(collection=self.collection, item=game).exists()
        )

        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(message_list[0].level, SUCCESS)
        self.assertIn("Gloomhaven", str(message_list[0]))

    def test_adding_catalogue_game_does_not_copy_it(self):
        game = self.create_catalogue_game()

        self.client.post(
            reverse("collection:add_from_catalogue", kwargs={"game_id": game.pk}),
            {"collection": self.collection.pk},
        )

        self.assertEqual(Game.objects.filter(name="Gloomhaven").count(), 1)

    def test_cannot_add_same_game_twice(self):
        game = self.create_catalogue_game()
        self.create_collection_item(game=game)

        response = self.client.post(
            reverse("collection:add_from_catalogue", kwargs={"game_id": game.pk}),
            {"collection": self.collection.pk},
        )

        self.assertRedirects(
            response,
            reverse("catalogue:catalogue_detail", kwargs={"game_id": game.pk}),
        )
        self.assertEqual(CollectionItem.objects.filter(item=game).count(), 1)

        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(message_list[0].level, ERROR)
        self.assertIn("already in that collection", str(message_list[0]))

    def test_cannot_add_to_another_users_collection(self):
        game = self.create_catalogue_game()

        self.client.post(
            reverse("collection:add_from_catalogue", kwargs={"game_id": game.pk}),
            {"collection": self.other_collection.pk},
        )

        self.assertFalse(CollectionItem.objects.filter(item=game).exists())

    def test_cannot_add_hand_added_game_from_catalogue(self):
        game = self.create_game(name="Secret Game", creator=self.other_user)

        response = self.client.post(
            reverse("collection:add_from_catalogue", kwargs={"game_id": game.pk}),
            {"collection": self.collection.pk},
        )

        self.assertEqual(response.status_code, 404)

    def test_add_from_catalogue_requires_login(self):
        game = self.create_catalogue_game()
        self.client.logout()

        response = self.client.post(
            reverse("collection:add_from_catalogue", kwargs={"game_id": game.pk}),
            {"collection": self.collection.pk},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(CollectionItem.objects.filter(item=game).exists())

    def test_catalogue_detail_shows_add_form_and_already_in(self):
        game = self.create_catalogue_game()
        self.create_collection_item(game=game)

        response = self.client.get(
            reverse("catalogue:catalogue_detail", kwargs={"game_id": game.pk})
        )

        self.assertContains(response, "Add to My Collection")
        self.assertContains(response, "Already in:")
        self.assertContains(response, "Family House")
        self.assertNotContains(response, "College Apartment")

    def test_catalogue_detail_asks_logged_out_user_to_log_in(self):
        game = self.create_catalogue_game()
        self.client.logout()

        response = self.client.get(
            reverse("catalogue:catalogue_detail", kwargs={"game_id": game.pk})
        )

        self.assertContains(response, "Log in to add this game to your collection")
        self.assertNotContains(response, "Add to My Collection")

    def test_editing_catalogue_game_only_changes_collection_details(self):
        game = self.create_catalogue_game()
        collection_item = self.create_collection_item(game=game)

        response = self.client.post(
            reverse("collection:game_edit", kwargs={"collection_item_id": collection_item.pk}),
            {
                "name": "Hacked Name",
                "min_players": 9,
                "collection": self.collection.pk,
                "family_favorite": "on",
                "notes": "Our favorite dungeon crawler.",
            },
        )

        self.assertRedirects(response, reverse("collection:game_list"))

        game.refresh_from_db()
        self.assertEqual(game.name, "Gloomhaven")
        self.assertEqual(game.min_players, 1)

        collection_item.refresh_from_db()
        self.assertTrue(collection_item.family_favorite)
        self.assertEqual(collection_item.notes, "Our favorite dungeon crawler.")

    def test_edit_page_hides_game_form_for_catalogue_game(self):
        game = self.create_catalogue_game()
        collection_item = self.create_collection_item(game=game)

        response = self.client.get(
            reverse("collection:game_edit", kwargs={"collection_item_id": collection_item.pk})
        )

        self.assertIsNone(response.context["game_form"])
        self.assertContains(response, "This game is from the catalogue")

    def test_edit_page_shows_game_form_for_hand_added_game(self):
        collection_item = self.create_collection_item()

        response = self.client.get(
            reverse("collection:game_edit", kwargs={"collection_item_id": collection_item.pk})
        )

        self.assertIsNotNone(response.context["game_form"])
        self.assertContains(response, "Game Information")

    def test_moving_game_into_collection_that_has_it_shows_error(self):
        second_collection = Collection.objects.create(user=self.user, name="Cabin")
        game = self.create_catalogue_game()
        self.create_collection_item(game=game)
        cabin_item = self.create_collection_item(collection=second_collection, game=game)

        response = self.client.post(
            reverse("collection:game_edit", kwargs={"collection_item_id": cabin_item.pk}),
            {"collection": self.collection.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("collection", response.context["collection_form"].errors)

        cabin_item.refresh_from_db()
        self.assertEqual(cabin_item.collection, second_collection)

    def test_game_list_shows_cards_with_images(self):
        game = self.create_catalogue_game()
        game.image_url = "https://example.com/gloomhaven.jpg"
        game.save()
        collection_item = self.create_collection_item(game=game)

        response = self.client.get(reverse("collection:game_list"))

        self.assertContains(response, "game-preview-card")
        self.assertContains(response, 'src="https://example.com/gloomhaven.jpg"')
        self.assertContains(
            response,
            reverse("collection:game_detail", kwargs={"collection_item_id": collection_item.pk}),
        )

    def test_game_list_shows_placeholder_without_image(self):
        self.create_collection_item()

        response = self.client.get(reverse("collection:game_list"))

        self.assertContains(response, "game-image-placeholder")

    def test_game_list_cards_keep_edit_and_delete_links(self):
        collection_item = self.create_collection_item()

        response = self.client.get(reverse("collection:game_list"))

        self.assertContains(
            response,
            reverse("collection:game_edit", kwargs={"collection_item_id": collection_item.pk}),
        )
        self.assertContains(
            response,
            reverse("collection:game_confirm_delete", kwargs={"collection_item_id": collection_item.pk}),
        )
        self.assertContains(response, "Family House")

    def test_empty_game_list_links_to_catalogue(self):
        response = self.client.get(reverse("collection:game_list"))

        self.assertContains(response, "You haven't added any games to your collection yet!")
        self.assertContains(response, reverse("catalogue:catalogue_list"))


class CollectionManagementTests(TestCase):
    def setUp(self):
        self.user = User(identifier="testuser", name="Test User")
        self.user.set_password("testpassword")
        self.user.save()

        self.other_user = User(identifier="otheruser", name="Other User")
        self.other_user.set_password("otherpassword")
        self.other_user.save()

        self.collection = Collection.objects.create(user=self.user, name="Family House")
        self.other_collection = Collection.objects.create(
            user=self.other_user, name="College Apartment"
        )

        self.client.force_login(self.user)

    def test_collection_list_shows_only_own_collections(self):
        response = self.client.get(reverse("collection:collection_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Family House")
        self.assertNotContains(response, "College Apartment")

    def test_collection_list_shows_game_count_and_cover(self):
        game = Game.objects.create(
            name="Catan", bgg_id=13, image_url="https://example.com/catan.jpg"
        )
        CollectionItem.objects.create(collection=self.collection, item=game)

        response = self.client.get(reverse("collection:collection_list"))

        self.assertContains(response, "1 game")
        self.assertContains(response, 'src="https://example.com/catan.jpg"')

    def test_create_collection(self):
        response = self.client.post(
            reverse("collection:collection_create"), {"name": "Cabin"}
        )

        collection = Collection.objects.get(name="Cabin")
        self.assertEqual(collection.user, self.user)
        self.assertRedirects(
            response,
            reverse("collection:collection_detail", kwargs={"collection_id": collection.pk}),
        )

    def test_create_collection_requires_name(self):
        response = self.client.post(reverse("collection:collection_create"), {"name": ""})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Collection.objects.filter(user=self.user).count(), 1)

    def test_collection_detail_shows_only_that_collections_games(self):
        cabin = Collection.objects.create(user=self.user, name="Cabin")
        catan = Game.objects.create(name="Catan", bgg_id=13)
        azul = Game.objects.create(name="Azul", bgg_id=230802)
        CollectionItem.objects.create(collection=self.collection, item=catan)
        CollectionItem.objects.create(collection=cabin, item=azul)

        response = self.client.get(
            reverse("collection:collection_detail", kwargs={"collection_id": cabin.pk})
        )

        self.assertContains(response, "Azul")
        self.assertNotContains(response, "Catan")
        self.assertContains(response, "1 game in this collection.")

    def test_rename_collection(self):
        response = self.client.post(
            reverse("collection:collection_edit", kwargs={"collection_id": self.collection.pk}),
            {"name": "Lake House"},
        )

        self.collection.refresh_from_db()
        self.assertEqual(self.collection.name, "Lake House")
        self.assertRedirects(
            response,
            reverse("collection:collection_detail", kwargs={"collection_id": self.collection.pk}),
        )

    def test_delete_collection_asks_for_confirmation(self):
        Collection.objects.create(user=self.user, name="Cabin")

        response = self.client.get(
            reverse("collection:collection_delete", kwargs={"collection_id": self.collection.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Collection.objects.filter(pk=self.collection.pk).exists())

    def test_delete_collection_keeps_catalogue_games(self):
        Collection.objects.create(user=self.user, name="Cabin")
        game = Game.objects.create(name="Catan", bgg_id=13)
        CollectionItem.objects.create(collection=self.collection, item=game)

        response = self.client.post(
            reverse("collection:collection_delete", kwargs={"collection_id": self.collection.pk})
        )

        self.assertRedirects(response, reverse("collection:collection_list"))
        self.assertFalse(Collection.objects.filter(pk=self.collection.pk).exists())
        self.assertFalse(CollectionItem.objects.filter(item=game).exists())
        self.assertTrue(Game.objects.filter(pk=game.pk).exists())

    def test_cannot_delete_last_collection(self):
        response = self.client.post(
            reverse("collection:collection_delete", kwargs={"collection_id": self.collection.pk})
        )

        self.assertTrue(Collection.objects.filter(pk=self.collection.pk).exists())

        message_list = list(get_messages(response.wsgi_request))
        self.assertEqual(message_list[0].level, ERROR)

    def test_cannot_view_rename_or_delete_other_users_collection(self):
        urls = [
            reverse("collection:collection_detail", kwargs={"collection_id": self.other_collection.pk}),
            reverse("collection:collection_edit", kwargs={"collection_id": self.other_collection.pk}),
            reverse("collection:collection_delete", kwargs={"collection_id": self.other_collection.pk}),
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {"name": "Stolen"}).status_code, 403)

        self.other_collection.refresh_from_db()
        self.assertEqual(self.other_collection.name, "College Apartment")

    def test_collection_pages_require_login(self):
        self.client.logout()

        urls = [
            reverse("collection:collection_list"),
            reverse("collection:collection_create"),
            reverse("collection:collection_detail", kwargs={"collection_id": self.collection.pk}),
            reverse("collection:collection_edit", kwargs={"collection_id": self.collection.pk}),
            reverse("collection:collection_delete", kwargs={"collection_id": self.collection.pk}),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response.url)

    def test_nav_links_to_my_collections(self):
        response = self.client.get(reverse("collection:home"))

        self.assertContains(response, reverse("collection:collection_list"))
        self.assertContains(response, "My Collections")


class FavoritesTests(TestCase):
    def setUp(self):
        self.user = User(identifier="testuser", name="Test User")
        self.user.set_password("testpassword")
        self.user.save()

        self.other_user = User(identifier="otheruser", name="Other User")
        self.other_user.set_password("otherpassword")
        self.other_user.save()

        self.collection = Collection.objects.create(user=self.user, name="Family House")
        self.cabin = Collection.objects.create(user=self.user, name="Cabin")
        self.other_collection = Collection.objects.create(
            user=self.other_user, name="College Apartment"
        )

        self.catan = Game.objects.create(
            name="Catan", bgg_id=13, image_url="https://example.com/catan.jpg"
        )
        self.azul = Game.objects.create(name="Azul", bgg_id=230802)

        self.client.force_login(self.user)

    def add(self, collection, game, favorite=False):
        return CollectionItem.objects.create(
            collection=collection, item=game, family_favorite=favorite
        )

    def test_favorites_page_shows_favorites_from_all_collections(self):
        self.add(self.collection, self.catan, favorite=True)
        self.add(self.cabin, self.azul, favorite=True)

        response = self.client.get(reverse("collection:favorites_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Catan")
        self.assertContains(response, "Azul")
        self.assertContains(response, "2 favorites from all of your collections.")

    def test_favorites_page_hides_non_favorites_and_other_users(self):
        self.add(self.collection, self.catan, favorite=True)
        self.add(self.collection, self.azul)
        ticket = Game.objects.create(name="Ticket to Ride", bgg_id=9209)
        self.add(self.other_collection, ticket, favorite=True)

        response = self.client.get(reverse("collection:favorites_list"))

        self.assertContains(response, "Catan")
        self.assertNotContains(response, "Azul")
        self.assertNotContains(response, "Ticket to Ride")

    def test_empty_favorites_redirects_with_message(self):
        response = self.client.get(reverse("collection:favorites_list"))

        self.assertRedirects(response, reverse("collection:collection_list"))
        message_list = list(get_messages(response.wsgi_request))
        self.assertIn("You don't have any favorites yet", str(message_list[0]))

    def test_favorites_card_appears_on_collections_page(self):
        self.add(self.collection, self.catan, favorite=True)

        response = self.client.get(reverse("collection:collection_list"))

        self.assertContains(response, "★ Favorites")
        self.assertContains(response, "1 favorite")
        self.assertContains(response, reverse("collection:favorites_list"))
        self.assertContains(response, 'src="https://example.com/catan.jpg"')

    def test_favorites_card_disappears_without_favorites(self):
        self.add(self.collection, self.catan)

        response = self.client.get(reverse("collection:collection_list"))

        self.assertNotContains(response, "★ Favorites")
        self.assertNotContains(response, reverse("collection:favorites_list"))

    def test_toggle_favorite_on_and_off(self):
        collection_item = self.add(self.collection, self.catan)
        url = reverse("collection:toggle_favorite", kwargs={"collection_item_id": collection_item.pk})

        response = self.client.post(url)
        collection_item.refresh_from_db()
        self.assertTrue(collection_item.family_favorite)
        self.assertRedirects(
            response,
            reverse("collection:game_detail", kwargs={"collection_item_id": collection_item.pk}),
        )

        self.client.post(url)
        collection_item.refresh_from_db()
        self.assertFalse(collection_item.family_favorite)

    def test_toggle_favorite_requires_post(self):
        collection_item = self.add(self.collection, self.catan)

        self.client.get(
            reverse("collection:toggle_favorite", kwargs={"collection_item_id": collection_item.pk})
        )

        collection_item.refresh_from_db()
        self.assertFalse(collection_item.family_favorite)

    def test_cannot_favorite_another_users_game(self):
        other_item = self.add(self.other_collection, self.catan)

        response = self.client.post(
            reverse("collection:toggle_favorite", kwargs={"collection_item_id": other_item.pk})
        )

        self.assertEqual(response.status_code, 403)
        other_item.refresh_from_db()
        self.assertFalse(other_item.family_favorite)

    def test_detail_page_shows_favorite_button(self):
        collection_item = self.add(self.collection, self.catan)
        url = reverse("collection:game_detail", kwargs={"collection_item_id": collection_item.pk})

        self.assertContains(self.client.get(url), "★ Add to Favorites")

        collection_item.family_favorite = True
        collection_item.save()

        self.assertContains(self.client.get(url), "Remove from Favorites")

    def test_favorite_star_shows_on_cards(self):
        self.add(self.collection, self.catan, favorite=True)

        response = self.client.get(reverse("collection:game_list"))

        self.assertContains(response, "★ Catan")

    def test_favorites_pages_require_login(self):
        collection_item = self.add(self.collection, self.catan)
        self.client.logout()

        for url in [
            reverse("collection:favorites_list"),
            reverse("collection:toggle_favorite", kwargs={"collection_item_id": collection_item.pk}),
        ]:
            with self.subTest(url=url):
                response = self.client.post(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response.url)


class NotYourCollectionTests(TestCase):
    def setUp(self):
        self.john = User(identifier="john", name="John")
        self.john.set_password("johnpassword")
        self.john.save()

        self.jane = User(identifier="jane", name="Jane")
        self.jane.set_password("janepassword")
        self.jane.save()

        self.johns_collection = Collection.objects.create(user=self.john, name="John's Games")
        Collection.objects.create(user=self.jane, name="Jane's Games")

        self.johns_item = CollectionItem.objects.create(
            collection=self.johns_collection,
            item=Game.objects.create(name="Catan", bgg_id=13),
            notes="Secret notes from John",
        )

        self.client.force_login(self.jane)

    def test_johns_game_shows_not_your_collection_page(self):
        response = self.client.get(
            reverse("collection:game_detail", kwargs={"collection_item_id": self.johns_item.pk})
        )

        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "collection/not_your_collection.html")
        self.assertContains(response, "This isn't your collection!", status_code=403)
        self.assertContains(response, reverse("login"), status_code=403)
        self.assertContains(response, reverse("collection:collection_list"), status_code=403)
        self.assertNotContains(response, "Secret notes from John", status_code=403)

    def test_johns_collection_page_shows_not_your_collection_page(self):
        response = self.client.get(
            reverse("collection:collection_detail", kwargs={"collection_id": self.johns_collection.pk})
        )

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "You are trying to view someone else's collection.", status_code=403)
        self.assertNotContains(response, "Catan", status_code=403)

    def test_all_of_johns_links_show_friendly_page(self):
        urls = [
            reverse("collection:game_edit", kwargs={"collection_item_id": self.johns_item.pk}),
            reverse("collection:game_confirm_delete", kwargs={"collection_item_id": self.johns_item.pk}),
            reverse("collection:toggle_favorite", kwargs={"collection_item_id": self.johns_item.pk}),
            reverse("collection:collection_edit", kwargs={"collection_id": self.johns_collection.pk}),
            reverse("collection:collection_delete", kwargs={"collection_id": self.johns_collection.pk}),
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.post(url, {"name": "Stolen", "notes": "changed"})
                self.assertEqual(response.status_code, 403)
                self.assertTemplateUsed(response, "collection/not_your_collection.html")

        self.johns_item.refresh_from_db()
        self.johns_collection.refresh_from_db()
        self.assertEqual(self.johns_item.notes, "Secret notes from John")
        self.assertFalse(self.johns_item.family_favorite)
        self.assertEqual(self.johns_collection.name, "John's Games")

    def test_missing_game_shows_friendly_not_found_page(self):
        response = self.client.get(
            reverse("collection:game_detail", kwargs={"collection_item_id": 99999})
        )

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "collection/not_your_collection.html")
        self.assertContains(response, "We couldn't find that game.", status_code=404)

    def test_missing_collection_shows_friendly_not_found_page(self):
        response = self.client.get(
            reverse("collection:collection_detail", kwargs={"collection_id": 99999})
        )

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "collection/not_your_collection.html")

    def test_logged_out_user_is_sent_to_login_first(self):
        self.client.logout()

        response = self.client.get(
            reverse("collection:game_detail", kwargs={"collection_item_id": self.johns_item.pk})
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_john_can_still_see_his_own_game(self):
        self.client.force_login(self.john)

        response = self.client.get(
            reverse("collection:game_detail", kwargs={"collection_item_id": self.johns_item.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Secret notes from John")
