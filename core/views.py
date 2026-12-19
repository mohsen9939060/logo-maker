"""Views: home page, language switch, health check and error pages."""
from django.http import (
    HttpResponse,
    HttpResponseNotAllowed,
    HttpResponseServerError,
    JsonResponse,
)
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET

from config.version import __version__
from core import i18n


@require_GET
def home(request):
    """Render the landing page (the logo engine arrives in step 2)."""
    return render(request, "core/home.html")


def set_language(request):
    """Store the chosen language in a cookie and go back to the previous page."""
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    target = request.POST.get("next", "/")
    if not url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        target = "/"
    response = HttpResponse(status=303)
    response["Location"] = target
    code = request.POST.get("language")
    if code in i18n.LANGUAGES:
        response.set_cookie(
            i18n.LANGUAGE_COOKIE,
            code,
            max_age=i18n.LANGUAGE_COOKIE_AGE,
            samesite="Lax",
            httponly=True,
        )
    return response


@require_GET
def health(request):
    """Tiny JSON endpoint used by scripts and tests."""
    return JsonResponse({"status": "ok", "version": __version__})


def not_found(request, exception=None):
    """Translated 404 page."""
    return render(request, "404.html", status=404)


def server_error(request):
    """Translated 500 page with a plain-text fallback if rendering fails again."""
    try:
        return render(request, "500.html", status=500)
    except Exception:  # noqa: BLE001 - the error page itself must never crash
        return HttpResponseServerError("500 Internal Server Error", content_type="text/plain")
