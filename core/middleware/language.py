"""Attach the active language and text direction to every request."""
from core import i18n


class LanguageMiddleware:
    """Set request.lang / request.lang_dir and the Content-Language header."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = i18n.resolve_language(
            request.COOKIES.get(i18n.LANGUAGE_COOKIE),
            request.headers.get("Accept-Language"),
        )
        request.lang = lang
        request.lang_dir = i18n.LANGUAGES[lang]
        response = self.get_response(request)
        response.headers["Content-Language"] = lang
        response.headers["Vary"] = "Cookie, Accept-Language"
        return response
