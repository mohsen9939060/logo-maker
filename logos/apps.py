"""App configuration for the logo engine."""
from django.apps import AppConfig


class LogosConfig(AppConfig):
    """Logo engine: text shaping, fonts, palettes, layouts, SVG rendering."""

    name = "logos"
    default_auto_field = "django.db.models.BigAutoField"
