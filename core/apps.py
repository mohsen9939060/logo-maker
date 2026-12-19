"""App configuration for the core app."""
from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Core UI shell: pages, language and theme handling."""

    name = "core"
    default_auto_field = "django.db.models.BigAutoField"
