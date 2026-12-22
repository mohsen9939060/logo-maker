"""URL routes of the logo engine."""
from django.urls import path

from logos import font_views, views

urlpatterns = [
    path("", views.index, name="home"),
    path("logo.svg", views.logo_svg, name="logo_svg"),
    path("fonts/", font_views.fonts_page, name="fonts"),
    path("fonts/upload/", font_views.fonts_upload, name="fonts_upload"),
    path("fonts/delete/", font_views.fonts_delete, name="fonts_delete"),
    path("fonts/toggle/", font_views.fonts_toggle, name="fonts_toggle"),
    path("fonts/preview.svg", font_views.font_preview, name="font_preview"),
]
