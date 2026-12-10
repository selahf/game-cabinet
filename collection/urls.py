from django.urls import path
from . import views

app_name = "collection"

urlpatterns = [
    path("", views.home, name="home"),
    path("games/", views.game_list, name="game_list"),
    path("games/add/", views.game_create, name="game_create"),
    path(
        "collection-items/<int:collection_item_id>/edit/",
        views.collection_item_edit,
        name="game_edit",
    ),
    path(
        "collection-items/<int:collection_item_id>/delete/",
        views.collection_item_delete,
        name="game_confirm_delete",
    ),
    path(
        "collection-items/<int:collection_item_id>/detail/",
        views.game_detail,
        name="game_detail",
    ),
    path(
        "catalogue-games/<int:game_id>/add/",
        views.add_from_catalogue,
        name="add_from_catalogue",
    ),
    path("favorites/", views.favorites_list, name="favorites_list"),
    path(
        "collection-items/<int:collection_item_id>/favorite/",
        views.toggle_favorite,
        name="toggle_favorite",
    ),
    path("collections/", views.collection_list, name="collection_list"),
    path("collections/new/", views.collection_create, name="collection_create"),
    path(
        "collections/<int:collection_id>/",
        views.collection_detail,
        name="collection_detail",
    ),
    path(
        "collections/<int:collection_id>/rename/",
        views.collection_edit,
        name="collection_edit",
    ),
    path(
        "collections/<int:collection_id>/delete/",
        views.collection_delete,
        name="collection_delete",
    ),
]
