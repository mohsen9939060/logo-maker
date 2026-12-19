"""URL routes of the core app."""
from django.urls import path

from core import views

app_name = "core"

urlpatterns = [
    path("i18n/set/", views.set_language, name="set_language"),
    path("healthz/", views.health, name="health"),
]
