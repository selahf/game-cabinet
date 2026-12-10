import csv
import os
import tempfile
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import GameForm
from .models import Game, Genre

class GameFormTests(TestCase):

    def test_valid_game_form(self):
        """
        A game with only a name should be valid.
        """
        form = GameForm(data={
            "name": "Plunder"
        })

        self.assertTrue(form.is_valid(), form.errors)

        game = form.save()

        self.assertEqual(game.name, "Plunder")
        self.assertEqual(Game.objects.count(), 1)

    def test_valid_complete_game_form(self):
        """
        A complete game with sensible values should be valid.
        """
        form = GameForm(data={
            "name": "Nintendo Monopoly",
            "year_published": 2010,
            "min_players": 2,
            "max_players": 8,
            "play_time_minutes": 75,
            "min_age": 8,
            "complexity": "4.5",
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_missing_name_is_invalid(self):
        """
        A game must have a name.
        """
        form = GameForm(data={})

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_max_players_cannot_be_less_than_min_players(self):
        """
        Maximum players cannot be below minimum players.
        """
        form = GameForm(data={
            "name": "Invalid Game",
            "min_players": 5,
            "max_players": 2,
        })

        self.assertFalse(form.is_valid())
        self.assertIn("max_players", form.errors)

    def test_min_players_must_be_at_least_one(self):
        """
        Minimum players cannot be zero.
        """
        form = GameForm(data={
            "name": "Invalid Game",
            "min_players": 0,
        })

        self.assertFalse(form.is_valid())
        self.assertIn("min_players", form.errors)

    def test_playtime_must_be_positive(self):
        """
        Playtime must be greater than zero.
        """
        form = GameForm(data={
            "name": "Invalid Game",
            "play_time_minutes": 0,
        })

        self.assertFalse(form.is_valid())
        self.assertIn("play_time_minutes", form.errors)

    def test_complexity_must_be_within_range(self):
        """
        Complexity must be between 1.0 and 5.0.
        """
        form = GameForm(data={
            "name": "Invalid Game",
            "complexity": "5.5",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("complexity", form.errors)

    def test_publication_year_cannot_be_in_future(self):
        """
        Publication year cannot exceed the current year.
        """
        future_year = timezone.localdate().year + 1

        form = GameForm(data={
            "name": "Future Game",
            "year_published": future_year,
        })

        self.assertFalse(form.is_valid())
        self.assertIn("year_published", form.errors)

    def test_multiple_genres_can_be_selected(self):
        """
        A game can belong to multiple genres.
        """
        strategy = Genre.objects.get(
            name="Competitive Strategy and Resource Management"
        )

        family = Genre.objects.get(
            name="Family Strategy"
        )

        form = GameForm(data={
            "name": "Catan",
            "genres": [strategy.pk, family.pk],
        })

        self.assertTrue(form.is_valid(), form.errors)

        game = form.save()

        self.assertEqual(game.genres.count(), 2)
        self.assertIn(strategy, game.genres.all())
        self.assertIn(family, game.genres.all())


class ImportGamesTests(TestCase):

    columns = [
        "BGGId", "Name", "Description", "YearPublished", "GameWeight",
        "MinPlayers", "MaxPlayers", "MfgPlaytime", "MfgAgeRec", "ImagePath",
        "Rank:boardgame", "Cat:Thematic", "Cat:Strategy", "Cat:War",
        "Cat:Family", "Cat:CGS", "Cat:Abstract", "Cat:Party", "Cat:Childrens",
    ]

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.temp_dir.name, "games.csv")

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_csv(self, rows):
        with open(self.csv_path, "w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=self.columns)
            writer.writeheader()
            for row in rows:
                full_row = {column: "0" for column in self.columns}
                full_row.update(row)
                writer.writerow(full_row)

    def run_import(self):
        output = StringIO()
        call_command("import_games", file=self.csv_path, stdout=output)
        return output.getvalue()

    def test_imports_game_details(self):
        self.write_csv([{
            "BGGId": "13",
            "Name": "Catan",
            "Description": "trade build settle",
            "YearPublished": "1995",
            "GameWeight": "2.2863",
            "MinPlayers": "3",
            "MaxPlayers": "4",
            "MfgPlaytime": "120",
            "MfgAgeRec": "10",
            "ImagePath": "https://example.com/catan.jpg",
            "Rank:boardgame": "429",
        }])

        self.run_import()

        game = Game.objects.get(bgg_id=13)
        self.assertEqual(game.name, "Catan")
        self.assertEqual(game.description, "")
        self.assertEqual(game.year_published, 1995)
        self.assertEqual(game.complexity, Decimal("2.3"))
        self.assertEqual(game.min_players, 3)
        self.assertEqual(game.max_players, 4)
        self.assertEqual(game.play_time_minutes, 120)
        self.assertEqual(game.min_age, 10)
        self.assertEqual(game.image_url, "https://example.com/catan.jpg")
        self.assertEqual(game.bgg_rank, 429)
        self.assertIsNone(game.created_by)

    def test_zero_and_negative_values_are_left_blank(self):
        self.write_csv([{
            "BGGId": "50",
            "Name": "Senet",
            "YearPublished": "-3500",
        }])

        self.run_import()

        game = Game.objects.get(bgg_id=50)
        self.assertIsNone(game.year_published)
        self.assertIsNone(game.complexity)
        self.assertIsNone(game.min_players)
        self.assertIsNone(game.max_players)
        self.assertIsNone(game.play_time_minutes)
        self.assertIsNone(game.min_age)

    def test_categories_become_genres(self):
        self.write_csv([{
            "BGGId": "1",
            "Name": "Die Macher",
            "Cat:Strategy": "1",
            "Cat:Family": "1",
        }])

        self.run_import()

        game = Game.objects.get(bgg_id=1)
        genre_names = set(game.genres.values_list("name", flat=True))
        self.assertEqual(genre_names, {"Strategy", "Family"})

    def test_accented_names_are_kept(self):
        self.write_csv([{"BGGId": "7", "Name": "Tal der Könige"}])

        self.run_import()

        self.assertTrue(Game.objects.filter(name="Tal der Könige").exists())

    def test_running_twice_does_not_duplicate_games(self):
        self.write_csv([
            {"BGGId": "1", "Name": "Die Macher", "Cat:Strategy": "1"},
            {"BGGId": "2", "Name": "Dragonmaster"},
        ])

        self.run_import()
        output = self.run_import()

        self.assertEqual(Game.objects.count(), 2)
        self.assertEqual(Game.objects.get(bgg_id=1).genres.count(), 1)
        self.assertIn("Added 0 games (2 skipped)", output)

    def test_existing_genres_are_kept(self):
        genre_count = Genre.objects.count()
        self.write_csv([{"BGGId": "1", "Name": "Die Macher"}])

        self.run_import()

        self.assertEqual(Genre.objects.count(), genre_count + 8)
        self.assertTrue(Genre.objects.filter(name="Family Strategy").exists())

    def test_missing_file_gives_error(self):
        with self.assertRaises(CommandError):
            call_command(
                "import_games",
                file=os.path.join(self.temp_dir.name, "missing.csv"),
                stdout=StringIO(),
            )


class CataloguePageTests(TestCase):

    def setUp(self):
        self.catan = Game.objects.create(
            name="Catan",
            description="trade build settle",
            bgg_id=13,
            bgg_rank=429,
            year_published=1995,
            min_players=3,
            max_players=4,
            image_url="https://example.com/catan.jpg",
        )
        self.gloomhaven = Game.objects.create(
            name="Gloomhaven",
            bgg_id=174430,
            bgg_rank=1,
        )

        user = get_user_model().objects.create_user(
            identifier="player", name="Player", password="PlayerPass-2026!"
        )
        self.homemade = Game.objects.create(
            name="Grandma's Card Game",
            created_by=user,
        )

    def test_logged_out_user_can_view_catalogue(self):
        response = self.client.get(reverse("catalogue:catalogue_list"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalogue/catalogue.html")
        self.assertContains(response, "Catan")
        self.assertContains(response, "https://example.com/catan.jpg")

    def test_hand_added_games_are_not_in_catalogue(self):
        response = self.client.get(reverse("catalogue:catalogue_list"))

        self.assertNotContains(response, "Grandma&#x27;s Card Game")
        self.assertNotContains(response, "Grandma's Card Game")

    def test_catalogue_is_sorted_by_rank(self):
        response = self.client.get(reverse("catalogue:catalogue_list"))

        games = list(response.context["page"].object_list)
        self.assertEqual(games, [self.gloomhaven, self.catan])

    def test_search_matches_titles(self):
        response = self.client.get(reverse("catalogue:catalogue_list"), {"q": "cat"})

        self.assertContains(response, "Catan")
        self.assertNotContains(response, "Gloomhaven")

    def test_search_does_not_match_descriptions(self):
        response = self.client.get(reverse("catalogue:catalogue_list"), {"q": "settle"})

        self.assertNotContains(response, "Catan")
        self.assertContains(response, "No games found.")

    def test_catalogue_shows_24_games_per_page(self):
        for number in range(30):
            Game.objects.create(name=f"Test Game {number}", bgg_id=1000 + number)

        response = self.client.get(reverse("catalogue:catalogue_list"))

        self.assertEqual(len(response.context["page"].object_list), 24)
        self.assertContains(response, "Page 1 of 2")

    def test_search_is_kept_between_pages(self):
        for number in range(30):
            Game.objects.create(name=f"Test Game {number}", bgg_id=1000 + number)

        response = self.client.get(reverse("catalogue:catalogue_list"), {"q": "test"})

        self.assertContains(response, "?q=test&page=2")

    def test_logged_out_user_can_view_game_detail(self):
        response = self.client.get(
            reverse("catalogue:catalogue_detail", kwargs={"game_id": self.catan.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalogue/game_detail.html")
        self.assertContains(response, "Catan")
        self.assertContains(response, "1995")
        self.assertContains(response, "3–4")

    def test_game_detail_hides_description_and_shows_unknown(self):
        response = self.client.get(
            reverse("catalogue:catalogue_detail", kwargs={"game_id": self.catan.pk})
        )

        self.assertNotContains(response, "trade build settle")
        self.assertNotContains(response, "Publisher")
        self.assertContains(response, "Unknown")

    def test_hand_added_game_has_no_catalogue_page(self):
        response = self.client.get(
            reverse("catalogue:catalogue_detail", kwargs={"game_id": self.homemade.pk})
        )

        self.assertEqual(response.status_code, 404)

    def test_catalogue_link_in_navigation(self):
        response = self.client.get(reverse("collection:home"))

        self.assertContains(response, reverse("catalogue:catalogue_list"))


class CatalogueFilterTests(TestCase):

    def setUp(self):
        self.strategy = Genre.objects.create(name="Strategy")
        self.family = Genre.objects.create(name="Family")

        self.chess = Game.objects.create(
            name="Chess",
            bgg_id=171,
            min_players=2,
            max_players=2,
            play_time_minutes=60,
            min_age=6,
            complexity=Decimal("3.7"),
        )
        self.chess.genres.add(self.strategy)

        self.ticket = Game.objects.create(
            name="Ticket to Ride",
            bgg_id=9209,
            min_players=2,
            max_players=5,
            play_time_minutes=60,
            min_age=8,
            complexity=Decimal("1.8"),
        )
        self.ticket.genres.add(self.family)

        self.twilight = Game.objects.create(
            name="Twilight Imperium",
            bgg_id=233078,
            min_players=3,
            max_players=8,
            play_time_minutes=480,
            min_age=14,
            complexity=Decimal("4.3"),
        )
        self.twilight.genres.add(self.strategy)

    def get_names(self, filters):
        response = self.client.get(reverse("catalogue:catalogue_list"), filters)
        return {game.name for game in response.context["page"].object_list}

    def test_filter_by_genre(self):
        names = self.get_names({"genre": self.family.pk})

        self.assertEqual(names, {"Ticket to Ride"})

    def test_filter_by_players(self):
        self.assertEqual(self.get_names({"players": "4"}), {"Ticket to Ride", "Twilight Imperium"})
        self.assertEqual(self.get_names({"players": "8"}), {"Twilight Imperium"})

    def test_filter_by_play_time(self):
        self.assertEqual(self.get_names({"time": "60"}), {"Chess", "Ticket to Ride"})
        self.assertEqual(self.get_names({"time": "over"}), {"Twilight Imperium"})

    def test_filter_by_age(self):
        self.assertEqual(self.get_names({"age": "8"}), {"Chess", "Ticket to Ride"})

    def test_filter_by_complexity(self):
        self.assertEqual(self.get_names({"complexity": "light"}), {"Ticket to Ride"})
        self.assertEqual(self.get_names({"complexity": "heavy"}), {"Chess", "Twilight Imperium"})

    def test_filters_combine_with_search(self):
        names = self.get_names({"q": "t", "genre": self.strategy.pk, "players": "3"})

        self.assertEqual(names, {"Twilight Imperium"})

    def test_bad_filter_values_are_ignored(self):
        names = self.get_names({"players": "lots", "genre": "abc", "complexity": "extreme"})

        self.assertEqual(names, {"Chess", "Ticket to Ride", "Twilight Imperium"})

    def test_only_catalogue_genres_are_listed(self):
        Genre.objects.create(name="Unused Genre")

        response = self.client.get(reverse("catalogue:catalogue_list"))

        genre_names = {genre.name for genre in response.context["genres"]}
        self.assertEqual(genre_names, {"Strategy", "Family"})

    def test_selected_filter_stays_selected(self):
        response = self.client.get(reverse("catalogue:catalogue_list"), {"time": "over"})

        self.assertContains(response, '<option value="over" selected>Over 2 hours</option>', html=True)

    def test_filters_are_kept_between_pages(self):
        for number in range(30):
            Game.objects.create(name=f"Test Game {number}", bgg_id=1000 + number, min_age=6)

        response = self.client.get(reverse("catalogue:catalogue_list"), {"age": "6"})

        self.assertContains(response, "?age=6&page=2")

    def test_no_results_message_for_filters(self):
        response = self.client.get(
            reverse("catalogue:catalogue_list"),
            {"genre": self.family.pk, "time": "over"},
        )

        self.assertContains(response, "We couldn't find any games that match your filters.")
