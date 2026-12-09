from django.contrib import admin
from .models import Collection, CollectionItem, Favorite, Rating


class CollectionAdmin(admin.ModelAdmin):
    list_display = ("name",)


admin.site.register(Collection, CollectionAdmin)


@admin.register(CollectionItem)
class CollectionItemAdmin(admin.ModelAdmin):
    list_display = ("item", "collection", "family_favorite", "date_added")
    list_filter = ("family_favorite",)
    search_fields = ("item__name", "collection__name", "collection__user__identifier")


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "item")
    search_fields = ("item__name", "user__identifier")


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ("user", "item", "score", "date_created")
    search_fields = ("item__name", "user__identifier")
