from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render, get_object_or_404, redirect

from catalogue.forms import GameForm
from catalogue.models import Game
from .models import Collection, CollectionItem
from .forms import CollectionForm, CollectionItemForm


def find_own_object(model, **lookups):
    return model.objects.filter(**lookups).first()


def not_your_collection(request, model, object_id):
    found = model.objects.filter(pk=object_id).exists()

    return render(
        request,
        "collection/not_your_collection.html",
        {"found": found},
        status=403 if found else 404,
    )

def home(request):
    primary_collection = None
    preview_items = []
    game_count = 0

    if request.user.is_authenticated:
        # Use the user's first-created collection as the featured collection.
        primary_collection = (
            request.user.collections
            .order_by("pk")
            .first()
        )

        if primary_collection:
            collection_games = (
                primary_collection.items
                .filter(item__game__isnull=False)
                .select_related("item", "item__game")
                .prefetch_related("item__game__genres")
                .order_by("-date_added", "-pk")
            )

            game_count = collection_games.count()
            preview_items = list(collection_games[:4])

    context = {
        "primary_collection": primary_collection,
        "preview_items": preview_items,
        "game_count": game_count,
    }

    return render(request, "home.html", context)


@login_required
def game_list(request):
    games = (
        CollectionItem.objects.filter(
            collection__user=request.user,  # collection owned by logged-in user
            item__game__isnull=False,  # only games for now
        )
        .select_related("collection", "item", "item__game")  # performance optimizations
        .prefetch_related("item__game__genres")
    )

    return render(request, "collection/game_list.html", {"games": games})


@login_required
def game_create(request):
    if request.method == "POST":
        game_form = GameForm(request.POST, request.FILES)
        collection_form = CollectionItemForm(request.POST, user=request.user)

        if game_form.is_valid() and collection_form.is_valid():
            # create a user-owned catalogue entry
            game = game_form.save(commit=False)
            game.created_by = request.user
            game.save()
            game_form.save_m2m()

            # create user's collection entry
            collection_item = collection_form.save(commit=False)
            collection_item.item = game
            collection_item.save()

            messages.success(
                request,
                f"{game.name} was successfully added to {collection_item.collection.name}!",
            )

            # redirect to collection page
            return redirect("collection:game_list")
        else:  # handling of invalid forms
            messages.error(
                request,
                "There was a problem with your submission. Please check the form and try again.",
            )
    else:  # handling of get requests
        game_form = GameForm()
        collection_form = CollectionItemForm(user=request.user)

    return render(
        request,
        "collection/game_form.html",
        {"game_form": game_form, "collection_form": collection_form},
    )


@login_required
def collection_item_edit(request, collection_item_id):
    collection_item = find_own_object(
        CollectionItem,
        pk=collection_item_id,
        collection__user=request.user,  # a user can only edit their own games
        item__game__isnull=False,
    )
    if collection_item is None:
        return not_your_collection(request, CollectionItem, collection_item_id)

    game = collection_item.item.game
    can_edit_game = game.bgg_id is None and game.created_by == request.user

    if request.method == "POST":
        game_form = None
        if can_edit_game:
            game_form = GameForm(request.POST, request.FILES, instance=game)

        collection_form = CollectionItemForm(
            request.POST, instance=collection_item, user=request.user
        )

        game_form_ok = game_form is None or game_form.is_valid()

        if game_form_ok and collection_form.is_valid():
            if game_form is not None:
                game_form.save()
            collection_form.save()

            messages.success(request, f"{game.name} was successfully updated!")
            return redirect("collection:game_list")
        else:
            messages.error(
                request,
                "There was a problem with your submission. Please check the form and try again.",
            )
    else:
        game_form = None
        if can_edit_game:
            game_form = GameForm(instance=game)
        collection_form = CollectionItemForm(
            instance=collection_item, user=request.user
        )

    return render(
        request,
        "collection/game_edit.html",
        {
            "game_form": game_form,
            "collection_form": collection_form,
            "collection_item": collection_item,
        },
    )


@login_required  # only authenticated users can access
def collection_item_delete(request, collection_item_id):
    collection_item = find_own_object(  # makes sure item belongs to logged-in user
        CollectionItem,
        pk=collection_item_id,
        collection__user=request.user,
        item__game__isnull=False,
    )
    if collection_item is None:
        return not_your_collection(request, CollectionItem, collection_item_id)

    if request.method == "POST":
        game_name = collection_item.item.name
        collection_name = collection_item.collection.name

        collection_item.delete()  # delete relationship, not the game itself

        messages.success(request, f"{game_name} was removed from {collection_name}.")

        return redirect("collection:game_list")

    return render(
        request,
        "collection/game_confirm_delete.html",
        {"collection_item": collection_item},
    )


@login_required
def game_detail(request, collection_item_id):
    collection_item = find_own_object(
        CollectionItem,
        pk=collection_item_id,
        collection__user=request.user,  # a user can only view their own game details
        item__game__isnull=False,
    )
    if collection_item is None:
        return not_your_collection(request, CollectionItem, collection_item_id)

    return render(
        request,
        "collection/game_detail.html",
        {"collection_item": collection_item},
    )


@login_required
def add_from_catalogue(request, game_id):
    game = get_object_or_404(Game, pk=game_id, bgg_id__isnull=False)

    if request.method != "POST":
        return redirect("catalogue:catalogue_detail", game_id=game.pk)

    collection_form = CollectionItemForm(
        request.POST, instance=CollectionItem(item=game), user=request.user
    )

    if collection_form.is_valid():
        collection_item = collection_form.save()

        messages.success(
            request,
            f"{game.name} was successfully added to {collection_item.collection.name}!",
        )
        return redirect("collection:game_list")

    if "collection" in collection_form.errors:
        messages.error(request, collection_form.errors["collection"][0])
    else:
        messages.error(
            request,
            "There was a problem adding this game. Please try again.",
        )

    return redirect("catalogue:catalogue_detail", game_id=game.pk)


def get_favorites(user):
    return (
        CollectionItem.objects.filter(
            collection__user=user,
            family_favorite=True,
            item__game__isnull=False,
        )
        .select_related("collection", "item", "item__game")
        .order_by("-date_added", "-pk")
    )


@login_required
def favorites_list(request):
    favorites = get_favorites(request.user)

    if not favorites.exists():
        messages.info(
            request,
            "You don't have any favorites yet. Mark a game as a Family Favorite to start your list.",
        )
        return redirect("collection:collection_list")

    return render(request, "collection/favorites.html", {"favorites": favorites})


@login_required
def toggle_favorite(request, collection_item_id):
    collection_item = find_own_object(
        CollectionItem,
        pk=collection_item_id,
        collection__user=request.user,
        item__game__isnull=False,
    )
    if collection_item is None:
        return not_your_collection(request, CollectionItem, collection_item_id)

    if request.method != "POST":
        return redirect("collection:game_detail", collection_item_id=collection_item.pk)

    collection_item.family_favorite = not collection_item.family_favorite
    collection_item.save(update_fields=["family_favorite"])

    if collection_item.family_favorite:
        messages.success(request, f"{collection_item.item.name} was added to your favorites!")
    else:
        messages.success(request, f"{collection_item.item.name} was removed from your favorites.")

    return redirect("collection:game_detail", collection_item_id=collection_item.pk)


@login_required
def collection_list(request):
    collections = (
        request.user.collections
        .annotate(game_count=Count("items"))
        .order_by("pk")
    )

    favorites = get_favorites(request.user)
    favorite_count = favorites.count()
    favorite_cover = favorites.exclude(item__image_url="").first()

    for collection in collections:
        cover = (
            collection.items
            .exclude(item__image_url="")
            .select_related("item")
            .order_by("-date_added", "-pk")
            .first()
        )
        collection.cover_url = cover.item.image_url if cover else ""

    return render(
        request,
        "collection/collection_list.html",
        {
            "collections": collections,
            "favorite_count": favorite_count,
            "favorite_cover_url": favorite_cover.item.image_url if favorite_cover else "",
        },
    )


@login_required
def collection_create(request):
    if request.method == "POST":
        form = CollectionForm(request.POST)

        if form.is_valid():
            collection = form.save(commit=False)
            collection.user = request.user
            collection.save()

            messages.success(request, f"{collection.name} was created!")
            return redirect("collection:collection_detail", collection_id=collection.pk)
        else:
            messages.error(
                request,
                "There was a problem with your submission. Please check the form and try again.",
            )
    else:
        form = CollectionForm()

    return render(
        request,
        "collection/collection_form.html",
        {"form": form, "heading": "New Collection", "button_text": "Create Collection"},
    )


@login_required
def collection_detail(request, collection_id):
    collection = find_own_object(Collection, pk=collection_id, user=request.user)
    if collection is None:
        return not_your_collection(request, Collection, collection_id)

    games = (
        collection.items
        .filter(item__game__isnull=False)
        .select_related("item", "item__game")
        .order_by("-date_added", "-pk")
    )

    return render(
        request,
        "collection/collection.html",
        {"collection": collection, "games": games},
    )


@login_required
def collection_edit(request, collection_id):
    collection = find_own_object(Collection, pk=collection_id, user=request.user)
    if collection is None:
        return not_your_collection(request, Collection, collection_id)

    if request.method == "POST":
        form = CollectionForm(request.POST, instance=collection)

        if form.is_valid():
            form.save()

            messages.success(request, f"{collection.name} was successfully renamed!")
            return redirect("collection:collection_detail", collection_id=collection.pk)
        else:
            messages.error(
                request,
                "There was a problem with your submission. Please check the form and try again.",
            )
    else:
        form = CollectionForm(instance=collection)

    return render(
        request,
        "collection/collection_form.html",
        {
            "form": form,
            "collection": collection,
            "heading": f"Rename {collection.name}",
            "button_text": "Save Changes",
        },
    )


@login_required
def collection_delete(request, collection_id):
    collection = find_own_object(Collection, pk=collection_id, user=request.user)
    if collection is None:
        return not_your_collection(request, Collection, collection_id)

    if request.user.collections.count() == 1:
        messages.error(request, "You need to keep at least one collection.")
        return redirect("collection:collection_detail", collection_id=collection.pk)

    if request.method == "POST":
        collection_name = collection.name
        collection.delete()

        messages.success(request, f"{collection_name} was deleted.")
        return redirect("collection:collection_list")

    return render(
        request,
        "collection/collection_confirm_delete.html",
        {"collection": collection},
    )
