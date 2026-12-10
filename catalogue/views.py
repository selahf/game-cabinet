from django.shortcuts import render
from django.core.paginator import Paginator
from django.db.models import F
from django.shortcuts import get_object_or_404

from .models import Game, Genre

# Create your views here.

PLAYER_OPTIONS = [
    ("1", "1"),
    ("2", "2"),
    ("3", "3"),
    ("4", "4"),
    ("5", "5"),
    ("6", "6"),
    ("7", "7"),
    ("8", "8+"),
]

PLAY_TIME_OPTIONS = [
    ("30", "30 minutes or less"),
    ("60", "1 hour or less"),
    ("120", "2 hours or less"),
    ("over", "Over 2 hours"),
]

AGE_OPTIONS = [
    ("6", "6+"),
    ("8", "8+"),
    ("10", "10+"),
    ("12", "12+"),
    ("14", "14+"),
]

COMPLEXITY_OPTIONS = [
    ("light", "Light (1–2)"),
    ("medium", "Medium (2–3.5)"),
    ("heavy", "Heavy (3.5–5)"),
]

COMPLEXITY_RANGES = {
    "light": (1, 2),
    "medium": (2, 3.5),
    "heavy": (3.5, 5.1),
}


def get_number(request, name):
    try:
        return int(request.GET.get(name, ""))
    except ValueError:
        return None


def catalogue_list(request):
    query = request.GET.get("q", "").strip()
    genre = get_number(request, "genre")
    players = get_number(request, "players")
    age = get_number(request, "age")
    play_time = request.GET.get("time", "")
    complexity = request.GET.get("complexity", "")

    games = Game.objects.filter(bgg_id__isnull=False)

    if query:
        games = games.filter(name__icontains=query)

    if genre:
        games = games.filter(genres__pk=genre)

    if players:
        if players >= 8:
            games = games.filter(max_players__gte=8)
        else:
            games = games.filter(min_players__lte=players, max_players__gte=players)

    if play_time == "over":
        games = games.filter(play_time_minutes__gt=120)
    elif play_time in ("30", "60", "120"):
        games = games.filter(play_time_minutes__lte=int(play_time))

    if age:
        games = games.filter(min_age__lte=age)

    if complexity in COMPLEXITY_RANGES:
        low, high = COMPLEXITY_RANGES[complexity]
        games = games.filter(complexity__gte=low, complexity__lt=high)

    games = games.order_by(F("bgg_rank").asc(nulls_last=True), "name")

    paginator = Paginator(games, 24)
    page = paginator.get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    genres = (
        Genre.objects.filter(games__bgg_id__isnull=False)
        .distinct()
        .order_by("name")
    )

    selected = {
        "genre": str(genre or ""),
        "players": str(players or ""),
        "time": play_time,
        "age": str(age or ""),
        "complexity": complexity,
    }

    filtering = bool(genre or players or age or play_time or complexity)

    return render(
        request,
        "catalogue/catalogue.html",
        {
            "page": page,
            "query": query,
            "genres": genres,
            "player_options": PLAYER_OPTIONS,
            "play_time_options": PLAY_TIME_OPTIONS,
            "age_options": AGE_OPTIONS,
            "complexity_options": COMPLEXITY_OPTIONS,
            "selected": selected,
            "filtering": filtering,
            "querystring": params.urlencode(),
        },
    )


def catalogue_detail(request, game_id):
    game = get_object_or_404(
        Game.objects.prefetch_related("genres"),
        pk=game_id,
        bgg_id__isnull=False,
    )

    collections = []
    already_in = []

    if request.user.is_authenticated:
        collections = request.user.collections.order_by("pk")
        already_in = collections.filter(items__item_id=game.pk)

    return render(
        request,
        "catalogue/game_detail.html",
        {
            "game": game,
            "collections": collections,
            "already_in": already_in,
        },
    )
