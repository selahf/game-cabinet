from django.contrib import admin

from .models import Game, Genre


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ("name", "publisher", "year_published", "min_players", "max_players", "created_by")
    list_filter = ("genres",)
    search_fields = ("name",)
    filter_horizontal = ("genres",)
    ordering = ("name",)
