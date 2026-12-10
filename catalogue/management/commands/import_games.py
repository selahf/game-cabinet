import csv
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalogue.models import Game, Genre

CATEGORY_GENRES = {
    "Cat:Thematic": "Thematic",
    "Cat:Strategy": "Strategy",
    "Cat:War": "War",
    "Cat:Family": "Family",
    "Cat:CGS": "Customizable",
    "Cat:Abstract": "Abstract",
    "Cat:Party": "Party",
    "Cat:Childrens": "Children's",
}


def to_number(value):
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return None

    if number <= 0:
        return None
    return number


def to_complexity(value):
    try:
        number = Decimal(value)
    except (TypeError, InvalidOperation):
        return None

    if number < 1 or number > 5:
        return None
    return number.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


class Command(BaseCommand):
    help = "Imports board games from the BoardGameGeek CSV into the catalogue."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default=str(settings.BASE_DIR / "data" / "games.csv"),
            help="Path to the games CSV file.",
        )

    def handle(self, *args, **options):
        path = Path(options["file"])

        if not path.exists():
            raise CommandError(f"Could not find {path}")

        genres = {}
        for column, genre_name in CATEGORY_GENRES.items():
            genres[column], created = Genre.objects.get_or_create(name=genre_name)

        existing_ids = set(
            Game.objects.exclude(bgg_id=None).values_list("bgg_id", flat=True)
        )

        GameGenre = Game.genres.through
        genre_links = []
        added = 0
        skipped = 0

        self.stdout.write("Importing games, this can take a minute...")

        with open(path, newline="", encoding="utf-8-sig") as csv_file:
            with transaction.atomic():
                for row in csv.DictReader(csv_file):
                    bgg_id = to_number(row.get("BGGId"))
                    name = (row.get("Name") or "").strip()

                    if bgg_id is None or not name or bgg_id in existing_ids:
                        skipped += 1
                        continue

                    game = Game.objects.create(
                        name=name[:200],
                        image_url=(row.get("ImagePath") or "").strip(),
                        year_published=to_number(row.get("YearPublished")),
                        min_players=to_number(row.get("MinPlayers")),
                        max_players=to_number(row.get("MaxPlayers")),
                        play_time_minutes=to_number(row.get("MfgPlaytime")),
                        min_age=to_number(row.get("MfgAgeRec")),
                        complexity=to_complexity(row.get("GameWeight")),
                        bgg_id=bgg_id,
                        bgg_rank=to_number(row.get("Rank:boardgame")),
                    )

                    for column, genre in genres.items():
                        if row.get(column) == "1":
                            genre_links.append(GameGenre(game=game, genre=genre))

                    existing_ids.add(bgg_id)
                    added += 1

                GameGenre.objects.bulk_create(genre_links)

        self.stdout.write(
            self.style.SUCCESS(f"Added {added} games ({skipped} skipped).")
        )
