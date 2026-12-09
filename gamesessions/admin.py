from django.contrib import admin

from .models import GameSession, SessionParticipant


class SessionParticipantInline(admin.TabularInline):
    model = SessionParticipant
    extra = 1


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ("game", "date_played")
    search_fields = ("game__name",)
    inlines = [SessionParticipantInline]


@admin.register(SessionParticipant)
class SessionParticipantAdmin(admin.ModelAdmin):
    list_display = ("player_name", "session", "placement", "is_winner")
    list_filter = ("is_winner",)
    search_fields = ("player_name", "session__game__name")
