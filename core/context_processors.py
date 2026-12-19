"""Template context shared by all pages."""
from django.conf import settings

from core import i18n, themes


def app_context(request):
    """Expose language, direction, theme list and version to templates."""
    lang = getattr(request, "lang", i18n.DEFAULT_LANGUAGE)
    return {
        "lang": lang,
        "lang_dir": i18n.LANGUAGES[lang],
        "languages": i18n.language_choices(lang),
        "themes": themes.THEMES,
        "default_light_theme": themes.DEFAULT_LIGHT_THEME,
        "default_dark_theme": themes.DEFAULT_DARK_THEME,
        "app_version": settings.APP_VERSION,
    }
