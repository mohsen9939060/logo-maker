"""URL routes of the logo engine."""
from django.urls import path

from logos import views

urlpatterns = [
    path("", views.index, name="home"),
    path("logo.svg", views.logo_svg, name="logo_svg"),
]
