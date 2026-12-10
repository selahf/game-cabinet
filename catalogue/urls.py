from django.urls import path
from . import views

app_name = "catalogue"

urlpatterns = [
    path("", views.catalogue_list, name="catalogue_list"),
    path("<int:game_id>/", views.catalogue_detail, name="catalogue_detail"),
]
